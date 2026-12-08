"""SQLite is authority; workers never commit. All mutations use explicit transactions."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3,os,uuid,hashlib,time
from .canonical import canonical,loads,digest
from .designs import FrozenCampaign,validate_frozen

SCHEMA="""
CREATE TABLE IF NOT EXISTS campaigns(id TEXT PRIMARY KEY,manifest BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS trials(id TEXT PRIMARY KEY,campaign TEXT NOT NULL REFERENCES campaigns(id),ordinal INTEGER NOT NULL,position INTEGER NOT NULL,spec BLOB NOT NULL,UNIQUE(campaign,ordinal),UNIQUE(campaign,position));
CREATE TABLE IF NOT EXISTS attempts(trial TEXT NOT NULL REFERENCES trials(id),ordinal INTEGER NOT NULL,lease TEXT NOT NULL UNIQUE,status TEXT NOT NULL CHECK(status IN ('running','succeeded','failed','timed_out','cancelled','interrupted')),started REAL NOT NULL,finished REAL,diagnostic TEXT,PRIMARY KEY(trial,ordinal));
CREATE TABLE IF NOT EXISTS observations(trial TEXT PRIMARY KEY REFERENCES trials(id),attempt INTEGER NOT NULL,blob TEXT NOT NULL,FOREIGN KEY(trial,attempt) REFERENCES attempts(trial,ordinal));
CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY,parent TEXT REFERENCES revisions(id),body BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS project_head(singleton INTEGER PRIMARY KEY CHECK(singleton=1),revision TEXT REFERENCES revisions(id));
CREATE TABLE IF NOT EXISTS commands(id INTEGER PRIMARY KEY AUTOINCREMENT,campaign TEXT NOT NULL REFERENCES campaigns(id),command TEXT NOT NULL,processed INTEGER NOT NULL DEFAULT 0);
"""

class Project:
    def __init__(self,path):
        self.path=Path(path).resolve()
        self.path.mkdir(parents=True,exist_ok=True)
        self.blobs=self.path/"blobs"
        self.blobs.mkdir(exist_ok=True)
        self.db=sqlite3.connect(self.path/"project.sqlite",timeout=3,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        version=self.db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0,1):
            self.db.close()
            raise ValueError("unsupported schema version")
        if version==0:
            self.db.executescript("BEGIN IMMEDIATE;"+SCHEMA+"PRAGMA user_version=1; COMMIT;")
        self._lock=None
    def close(self):
        if self._lock is not None:
            raise RuntimeError("release scheduler lock before close")
        self.db.close()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction: self.db.execute("ROLLBACK")
            raise
    @contextmanager
    def scheduler_lock(self):
        if self._lock is not None: raise RuntimeError("already locked")
        f=open(self.path/"scheduler.lock","a+b")
        try:
            if os.name=="nt":
                import msvcrt
                f.seek(0,2)
                if f.tell()==0: f.write(b"0"); f.flush()
                f.seek(0)
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self._lock=f
            try:
                yield
            finally:
                self._lock=None
                if os.name=="nt":
                    f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
                else: fcntl.flock(f,fcntl.LOCK_UN)
        finally: f.close()
    def revise(self,body,expected=None):
        data=canonical(body)
        rid=digest("aetherexperiment/revision/v1",expected,body)
        with self.transaction():
            row=self.db.execute("SELECT revision FROM project_head WHERE singleton=1").fetchone()
            if (row[0] if row else None)!=expected: raise ValueError("revision conflict")
            self.db.execute("INSERT INTO revisions VALUES(?,?,?)",(rid,expected,data))
            self.db.execute("INSERT INTO project_head VALUES(1,?) ON CONFLICT(singleton) DO UPDATE SET revision=excluded.revision",(rid,))
        return rid
    def submit(self,frozen,registry=None):
        validate_frozen(frozen,registry)
        raw=canonical(frozen.model_dump(mode="json"))
        with self.transaction():
            old=self.db.execute("SELECT manifest FROM campaigns WHERE id=?",(frozen.id,)).fetchone()
            if old:
                if old[0]!=raw: raise ValueError("campaign identity conflict")
                return frozen.id
            self.db.execute("INSERT INTO campaigns VALUES(?,?)",(frozen.id,raw))
            position={tid:i for i,tid in enumerate(frozen.order)}
            self.db.executemany("INSERT INTO trials VALUES(?,?,?,?,?)",[(t.id,frozen.id,t.ordinal,position[t.id],canonical(t.model_dump(mode="json"))) for t in frozen.trials])
        return frozen.id
    def campaign(self,cid):
        row=self.db.execute("SELECT manifest FROM campaigns WHERE id=?",(cid,)).fetchone()
        if row is None: raise ValueError("unknown campaign")
        return FrozenCampaign.from_json(row[0])
    def recover(self):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        with self.transaction():
            return self.db.execute("UPDATE attempts SET status='interrupted',finished=?,diagnostic='previous scheduler exited' WHERE status='running'",(time.time(),)).rowcount
    def claim(self,tid,max_attempts):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        with self.transaction():
            if self.db.execute("SELECT 1 FROM observations WHERE trial=?",(tid,)).fetchone(): raise ValueError("already succeeded")
            row=self.db.execute("SELECT ordinal,status FROM attempts WHERE trial=? ORDER BY ordinal DESC LIMIT 1",(tid,)).fetchone()
            n=1 if row is None else row[0]+1
            if n>max_attempts or (row and row[1]=="running"): raise ValueError("attempt unavailable")
            lease=uuid.uuid4().hex
            self.db.execute("INSERT INTO attempts(trial,ordinal,lease,status,started) VALUES(?,?,?,'running',?)",(tid,n,lease,time.time()))
        return lease
    def _blob_path(self,sha):
        if len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha): raise ValueError("invalid blob hash")
        return self.blobs/sha
    def read_blob(self,sha):
        p=self._blob_path(sha)
        if p.is_symlink(): raise ValueError("symlink blob")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError("corrupt blob")
        return raw
    def publish(self,raw,quota):
        sha=hashlib.sha256(raw).hexdigest()
        target=self._blob_path(sha)
        if target.exists():
            if self.read_blob(sha)!=raw: raise ValueError("hash conflict")
            return sha
        used=sum(p.stat().st_size for p in self.blobs.iterdir() if p.is_file())
        if used+len(raw)>quota: raise ValueError("artifact quota exceeded")
        stage=self.blobs/(".stage-"+uuid.uuid4().hex)
        try:
            with stage.open("xb") as f: f.write(raw); f.flush(); os.fsync(f.fileno())
            os.replace(stage,target)
        finally:
            stage.unlink(missing_ok=True)
        return sha
    def finish(self,tid,lease,status,result=None,diagnostic=None,quota=1024**3):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        if status not in {"succeeded","failed","timed_out","cancelled","interrupted"}: raise ValueError("invalid terminal state")
        if (status=="succeeded")!=(result is not None): raise ValueError("result/status mismatch")
        with self.transaction():
            row=self.db.execute("SELECT ordinal FROM attempts WHERE trial=? AND lease=? AND status='running'",(tid,lease)).fetchone()
            if row is None: return False
            if status=="succeeded":
                sha=self.publish(canonical(result),quota)
                self.db.execute("INSERT INTO observations VALUES(?,?,?)",(tid,row[0],sha))
            self.db.execute("UPDATE attempts SET status=?,finished=?,diagnostic=? WHERE lease=?",(status,time.time(),None if diagnostic is None else str(diagnostic)[:4096],lease))
        return True
    def trials(self,cid):
        rows=self.db.execute("""SELECT t.id,t.spec,COALESCE(a.status,'queued') AS state,a.ordinal AS attempt,o.blob
        FROM trials t LEFT JOIN attempts a ON a.trial=t.id AND a.ordinal=(SELECT MAX(b.ordinal) FROM attempts b WHERE b.trial=t.id)
        LEFT JOIN observations o ON o.trial=t.id WHERE t.campaign=? ORDER BY t.position""",(cid,))
        return [dict(id=r["id"],spec=loads(r["spec"]),state=r["state"],attempt=r["attempt"],blob=r["blob"]) for r in rows]
    def results(self,cid):
        return [dict(r, result=loads(self.read_blob(r["blob"])) if r["blob"] else None) for r in self.trials(cid)]
    def backup(self,destination):
        """Quiescent snapshot with verified referenced blobs; never copy live WAL files."""
        dest=Path(destination).resolve()
        if dest.exists(): raise ValueError("backup destination exists")
        import shutil
        with self.scheduler_lock():
            stage=dest.with_name(dest.name+".stage-"+uuid.uuid4().hex)
            stage.mkdir(parents=True)
            try:
                (stage/"blobs").mkdir()
                with sqlite3.connect(stage/"project.sqlite") as db:
                    self.db.backup(db)
                for row in self.db.execute("SELECT DISTINCT blob FROM observations"):
                    raw=self.read_blob(row[0])
                    (stage/"blobs"/row[0]).write_bytes(raw)
                with Project(stage) as clone:
                    check=clone.integrity()
                    if check["sqlite"]!=["ok"] or check["foreign_keys"] or check["corrupt"]: raise ValueError("backup integrity failure")
                os.replace(stage,dest)
            finally:
                if stage.exists(): shutil.rmtree(stage)
        return dest
    def integrity(self):
        bad=[]
        refs={r[0] for r in self.db.execute("SELECT blob FROM observations")}
        for sha in refs:
            try: self.read_blob(sha)
            except (OSError,ValueError) as e: bad.append((sha,str(e)))
        return {"sqlite":[r[0] for r in self.db.execute("PRAGMA integrity_check")],"foreign_keys":[tuple(r) for r in self.db.execute("PRAGMA foreign_key_check")],"corrupt":bad,"orphans":sorted(p.name for p in self.blobs.iterdir() if p.name not in refs)}
