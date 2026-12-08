"""SQLite is authority; workers never commit. All mutations use explicit transactions."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3,os,uuid,hashlib,time
from collections import Counter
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
        if self.blobs.is_symlink():raise ValueError("blob directory must not be a symlink")
        self.db=sqlite3.connect(self.path/"project.sqlite",timeout=3,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        # Existing WAL databases need no repeated write-mode negotiation during UI polling.
        if self.db.execute("PRAGMA journal_mode").fetchone()[0].lower()!="wal":
            self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        version=self.db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0,1,2,3,4,5,6):
            self.db.close()
            raise ValueError("unsupported schema version")
        if version==0:
            self.db.executescript("BEGIN IMMEDIATE;"+SCHEMA+"PRAGMA user_version=1; COMMIT;")
            version=1
        if version==1:
            self.db.executescript("BEGIN IMMEDIATE; ALTER TABLE attempts ADD COLUMN metadata BLOB; PRAGMA user_version=2; COMMIT;")
            version=2
        if version==2:
            self.db.executescript("BEGIN IMMEDIATE; CREATE TABLE IF NOT EXISTS inputs(sha TEXT PRIMARY KEY,bytes INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS quarantined(sha TEXT PRIMARY KEY,reason TEXT NOT NULL,at REAL NOT NULL); PRAGMA user_version=3; COMMIT;")
            version=3
        if version==3:
            self.db.executescript("BEGIN IMMEDIATE; CREATE TABLE IF NOT EXISTS analyses(id TEXT PRIMARY KEY,campaign TEXT NOT NULL REFERENCES campaigns(id),body BLOB NOT NULL); CREATE TABLE IF NOT EXISTS imported_observations(id TEXT PRIMARY KEY,body BLOB NOT NULL); PRAGMA user_version=4; COMMIT;")
            version=4
        if version==4:
            self.db.executescript("BEGIN IMMEDIATE; CREATE TABLE IF NOT EXISTS trial_controls(trial TEXT PRIMARY KEY REFERENCES trials(id), state TEXT NOT NULL CHECK(state=\'cancelled\'), at REAL NOT NULL, reason TEXT NOT NULL); CREATE TABLE IF NOT EXISTS analysis_keys(key TEXT PRIMARY KEY,id TEXT NOT NULL REFERENCES analyses(id)); PRAGMA user_version=5; COMMIT;")
        version=self.db.execute("PRAGMA user_version").fetchone()[0]
        if version==5:
            self.db.executescript("BEGIN IMMEDIATE; CREATE TABLE IF NOT EXISTS replay_evidence(campaign TEXT PRIMARY KEY REFERENCES campaigns(id),body BLOB NOT NULL); PRAGMA user_version=6; COMMIT;")
        self._lock=None
        self._campaign_cache={}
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
    def record_frozen_revision(self,frozen):
        body={"campaign":frozen.id,"design_digest":frozen.design_digest,"plan":frozen.plan.model_dump(mode="json")}
        row=self.db.execute("SELECT revision FROM project_head WHERE singleton=1").fetchone()
        parent=row[0] if row else None
        if parent:
            previous=self.db.execute("SELECT body FROM revisions WHERE id=?",(parent,)).fetchone()
            if previous and loads(previous[0])==body:return parent
        return self.revise(body,parent)
    def import_input(self,raw,identifier="series",unit="1",quota=1024**3):
        from .inputs import describe
        ref=describe(raw,identifier,unit)
        with self.transaction():
            self.publish(raw,quota)
            self.db.execute("INSERT OR IGNORE INTO inputs VALUES(?,?)",(ref.sha256,ref.bytes))
        return ref
    def input_payload(self,frozen):
        from .inputs import validate_series
        result={}
        for ref in frozen.plan.inputs:
            row=self.db.execute("SELECT bytes FROM inputs WHERE sha=?",(ref.sha256,)).fetchone()
            if row is None or row[0]!=ref.bytes:raise ValueError("missing admitted input artifact")
            raw=self.read_blob(ref.sha256)
            if len(raw)!=ref.bytes:raise ValueError("input byte count mismatch")
            result[ref.id]=validate_series(raw)
        return result
    def submit(self,frozen,registry=None):
        validate_frozen(frozen,registry)
        self.input_payload(frozen)
        raw=canonical(frozen.model_dump(mode="json"))
        with self.transaction():
            old=self.db.execute("SELECT manifest FROM campaigns WHERE id=?",(frozen.id,)).fetchone()
            if old:
                if old[0]!=raw: raise ValueError("campaign identity conflict")
                return frozen.id
            self.db.execute("INSERT INTO campaigns VALUES(?,?)",(frozen.id,raw))
            position={tid:i for i,tid in enumerate(frozen.order)}
            self.db.executemany("INSERT INTO trials VALUES(?,?,?,?,?)",[(t.id,frozen.id,t.ordinal,position[t.id],canonical(t.model_dump(mode="json"))) for t in frozen.trials])
            body={"campaign":frozen.id,"design_digest":frozen.design_digest,"plan":frozen.plan.model_dump(mode="json")}
            previous=self.db.execute("SELECT revision FROM project_head WHERE singleton=1").fetchone()
            parent=previous[0] if previous else None
            rid=digest("aetherexperiment/revision/v1",parent,body)
            self.db.execute("INSERT INTO revisions VALUES(?,?,?)",(rid,parent,canonical(body)))
            self.db.execute("INSERT INTO project_head VALUES(1,?) ON CONFLICT(singleton) DO UPDATE SET revision=excluded.revision",(rid,))
        return frozen.id
    def campaign(self,cid):
        row=self.db.execute("SELECT manifest FROM campaigns WHERE id=?",(cid,)).fetchone()
        if row is None: raise ValueError("unknown campaign")
        cached=self._campaign_cache.get(cid)
        if cached is None or cached[0]!=row[0]:
            cached=(row[0],FrozenCampaign.from_json(row[0]))
            self._campaign_cache[cid]=cached
        return cached[1]
    def recover(self):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        report=self.integrity()
        if report["sqlite"]!=["ok"] or report["foreign_keys"]:raise ValueError("project database integrity failure")
        bad=report["corrupt"]
        if bad:
            with self.transaction():self.db.executemany("INSERT OR REPLACE INTO quarantined VALUES(?,?,?)",[(sha,reason,time.time()) for sha,reason in bad])
            raise ValueError("quarantined corrupt referenced artifacts; recovery refused")
        with self.transaction():
            return self.db.execute("UPDATE attempts SET status='interrupted',finished=?,diagnostic='previous scheduler exited' WHERE status='running'",(time.time(),)).rowcount
    def claim(self,tid,max_attempts):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        with self.transaction():
            if self.db.execute("SELECT 1 FROM observations WHERE trial=?",(tid,)).fetchone(): raise ValueError("already succeeded")
            row=self.db.execute("SELECT ordinal,status FROM attempts WHERE trial=? ORDER BY ordinal DESC LIMIT 1",(tid,)).fetchone()
            n=1 if row is None else row[0]+1
            campaign=self.db.execute("SELECT campaign FROM trials WHERE id=?",(tid,)).fetchone()
            if campaign is None:raise ValueError("unknown trial")
            cap=self.campaign(campaign[0]).plan.budget.max_attempts
            if n>min(cap,max_attempts) or (row and row[1]=="running"): raise ValueError("attempt unavailable")
            lease=uuid.uuid4().hex
            self.db.execute("DELETE FROM trial_controls WHERE trial=?",(tid,))
            self.db.execute("INSERT INTO attempts(trial,ordinal,lease,status,started) VALUES(?,?,?,'running',?)",(tid,n,lease,time.time()))
        return lease
    def note_dispatch(self,tid,lease,metadata):
        if self._lock is None:raise RuntimeError("scheduler lock required")
        with self.transaction():
            return self.db.execute("UPDATE attempts SET metadata=? WHERE trial=? AND lease=? AND status='running'",(canonical(metadata),tid,lease)).rowcount==1
    def _blob_path(self,sha):
        if len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha): raise ValueError("invalid blob hash")
        return self.blobs/sha
    def read_blob(self,sha):
        p=self._blob_path(sha)
        if p.is_symlink(): raise ValueError("symlink blob")
        with p.open("rb") as f:raw=f.read(10*1024*1024+1)
        if len(raw)>10*1024*1024:raise ValueError("blob exceeds core size limit")
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError("corrupt blob")
        return raw
    def publish(self,raw,quota):
        sha=hashlib.sha256(raw).hexdigest()
        target=self._blob_path(sha)
        if target.is_symlink():raise ValueError("symlink blob destination")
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
    def finish(self,tid,lease,status,result=None,diagnostic=None,quota=1024**3,metadata=None,registry=None):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        if status not in {"succeeded","failed","timed_out","cancelled","interrupted"}: raise ValueError("invalid terminal state")
        if (status=="succeeded")!=(result is not None): raise ValueError("result/status mismatch")
        with self.transaction():
            row=self.db.execute("SELECT ordinal FROM attempts WHERE trial=? AND lease=? AND status='running'",(tid,lease)).fetchone()
            if row is None: return False
            if status=="succeeded":
                cid=self.db.execute("SELECT campaign FROM trials WHERE id=?",(tid,)).fetchone()[0]
                frozen=self.campaign(cid)
                from .registry import builtin_registry,measurement
                e=(registry or builtin_registry()).validate(frozen.plan)
                if e.code_identity!=frozen.evaluator_code:raise ValueError("evaluator code identity mismatch")
                measurement(e,result,frozen.plan.budget.result_bytes)
                sha=self.publish(canonical(result),min(quota,frozen.plan.budget.artifact_bytes))
                self.db.execute("INSERT INTO observations VALUES(?,?,?)",(tid,row[0],sha))
            self.db.execute("UPDATE attempts SET status=?,finished=?,diagnostic=?,metadata=? WHERE lease=?",(status,time.time(),None if diagnostic is None else str(diagnostic)[:4096],canonical(metadata) if metadata is not None else None,lease))
        return True
    def cache_analysis(self,cid,analysis,lookup=None):
        """Immutable derived analysis keyed by full result identity, not attempt count."""
        key=digest("aetherexperiment/analysis/v1",analysis)
        raw=canonical(analysis)
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO analyses VALUES(?,?,?)",(key,cid,raw))
            if lookup is not None:self.db.execute("INSERT OR IGNORE INTO analysis_keys VALUES(?,?)",(lookup,key))
        return key
    def cached_analysis(self,key):
        row=self.db.execute("SELECT a.id,a.body FROM analysis_keys k JOIN analyses a ON a.id=k.id WHERE k.key=?",(key,)).fetchone()
        return {"id":row[0],"analysis":loads(row[1])} if row else None
    def analysis_history(self,cid):
        self.campaign(cid)
        return [{"id":r[0],"analysis":loads(r[1])} for r in self.db.execute("SELECT id,body FROM analyses WHERE campaign=? ORDER BY rowid DESC LIMIT 100",(cid,))]
    def import_observation(self,body):
        """Explicit external evidence, never admitted to the executed trial ledger."""
        if type(body) is not dict or set(body)!={"source","metric","unit","value","experimental_unit"}:
            raise ValueError("invalid observational evidence envelope")
        if any(type(body[k]) is not str or not 1<=len(body[k])<=512 for k in ("source","metric","unit","experimental_unit")):
            raise ValueError("invalid observational metadata")
        from math import isfinite
        v=body["value"]
        if type(v) not in (int,float) or (type(v) is int and v.bit_length()>1023) or not isfinite(v):
            raise ValueError("invalid observational value")
        body=dict(body,origin="imported_unverified",executed=False)
        key=digest("aetherexperiment/imported/v1",body)
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO imported_observations VALUES(?,?)",(key,canonical(body)))
        return {"id":key,**body}
    def record_replay(self,cid,report):
        self.campaign(cid)
        if report["campaign"]!=cid:raise ValueError("replay campaign mismatch")
        with self.transaction():self.db.execute("INSERT INTO replay_evidence VALUES(?,?)",(cid,canonical(report)))
    def replay_evidence(self,cid):
        row=self.db.execute("SELECT body FROM replay_evidence WHERE campaign=?",(cid,)).fetchone()
        return loads(row[0]) if row else None
    def imported_observations(self):
        return [{"id":r[0],**loads(r[1])} for r in self.db.execute("SELECT id,body FROM imported_observations ORDER BY rowid DESC LIMIT 100")]
    _TRIAL_JOIN="""FROM trials t LEFT JOIN attempts a ON a.trial=t.id AND a.ordinal=(SELECT MAX(b.ordinal) FROM attempts b WHERE b.trial=t.id)
        LEFT JOIN observations o ON o.trial=t.id LEFT JOIN trial_controls c ON c.trial=t.id"""
    _STATE="COALESCE(c.state,a.status,'queued')"
    def _trial_rows(self,cid,limit=None,offset=0,state=None):
        sql="SELECT t.id,t.spec,"+self._STATE+" AS state,a.ordinal AS attempt,o.blob,c.reason AS control "+self._TRIAL_JOIN+" WHERE t.campaign=?"
        args=[cid]
        if state is not None:sql+=" AND "+self._STATE+"=?";args.append(state)
        sql+=" ORDER BY t.position"
        if limit is not None:sql+=" LIMIT ? OFFSET ?";args.extend((limit,offset))
        return [dict(id=r["id"],spec=loads(r["spec"]),state=r["state"],attempt=r["attempt"],blob=r["blob"],control=r["control"]) for r in self.db.execute(sql,args)]
    def trials(self,cid):
        return self._trial_rows(cid)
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
                integrity=self.integrity()
                if integrity["sqlite"]!=["ok"] or integrity["foreign_keys"] or integrity["corrupt"]:raise ValueError("source integrity failure")
                (stage/"blobs").mkdir()
                db=sqlite3.connect(stage/"project.sqlite")
                try: self.db.backup(db)
                finally: db.close()
                snap=sqlite3.connect(stage/"project.sqlite")
                try: refs=list(snap.execute("SELECT blob FROM observations UNION SELECT sha FROM inputs"))
                finally:snap.close()
                for row in refs:
                    raw=self.read_blob(row[0])
                    (stage/"blobs"/row[0]).write_bytes(raw)
                with Project(stage) as clone:
                    check=clone.integrity()
                    if check["sqlite"]!=["ok"] or check["foreign_keys"] or check["corrupt"]: raise ValueError("backup integrity failure")
                os.replace(stage,dest)
            finally:
                if stage.exists(): shutil.rmtree(stage)
        return dest
    def command(self,cid,command):
        if command not in ("pause","cancel"): raise ValueError("invalid active scheduler command")
        self.campaign(cid)
        with self.transaction():
            return self.db.execute("INSERT INTO commands(campaign,command) VALUES(?,?)",(cid,command)).lastrowid
    def take_commands(self,cid):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        with self.transaction():
            rows=list(self.db.execute("SELECT id,command FROM commands WHERE campaign=? AND processed=0 ORDER BY id",(cid,)))
            self.db.executemany("UPDATE commands SET processed=1 WHERE id=?",[(r[0],) for r in rows])
        return [r[1] for r in rows]
    def cancel_pending(self,cid):
        if self._lock is None: raise RuntimeError("scheduler lock required")
        with self.transaction():
            rows=list(self.db.execute("SELECT id FROM trials WHERE campaign=? AND NOT EXISTS (SELECT 1 FROM attempts WHERE trial=trials.id)",(cid,)))
            now=time.time()
            self.db.executemany("INSERT OR IGNORE INTO trial_controls VALUES(?,'cancelled',?,'cancelled before dispatch')",[(r[0],now) for r in rows])
    def attempts(self,cid,limit=100,offset=0):
        if not 1<=limit<=1000 or offset<0: raise ValueError("invalid pagination")
        rows=[dict(r) for r in self.db.execute("SELECT a.* FROM attempts a JOIN trials t ON a.trial=t.id WHERE t.campaign=? ORDER BY t.position,a.ordinal LIMIT ? OFFSET ?",(cid,limit,offset))]
        for row in rows:
            if row["metadata"] is not None: row["metadata"]=loads(row["metadata"])
        return rows
    def list_campaigns(self):
        return [r[0] for r in self.db.execute("SELECT id FROM campaigns ORDER BY rowid DESC LIMIT 1000")]
    def trial_page(self,cid,limit=100,offset=0,state=None):
        if not 1<=limit<=100 or offset<0: raise ValueError("invalid pagination")
        sql="SELECT count(*) "+self._TRIAL_JOIN+" WHERE t.campaign=?";args=[cid]
        if state is not None:sql+=" AND "+self._STATE+"=?";args.append(state)
        return {"total":self.db.execute(sql,args).fetchone()[0],"rows":self._trial_rows(cid,limit,offset,state)}
    def artifact_for_trial(self,cid,tid):
        row=self.db.execute("SELECT o.blob FROM observations o JOIN trials t ON t.id=o.trial WHERE t.campaign=? AND t.id=?",(cid,tid)).fetchone()
        if row is None: raise ValueError("no accepted observation")
        return loads(self.read_blob(row[0]))
    def status(self,cid):
        self.campaign(cid)
        counts=Counter({r[0]:r[1] for r in self.db.execute("SELECT "+self._STATE+",count(*) "+self._TRIAL_JOIN+" WHERE t.campaign=? GROUP BY "+self._STATE,(cid,))})
        planned=sum(counts.values())
        return {"campaign":cid,"planned":planned,"counts":{k:counts[k] for k in ("queued","running","succeeded","failed","timed_out","cancelled","interrupted")},"attempts":self.db.execute("SELECT count(*) FROM attempts a JOIN trials t ON a.trial=t.id WHERE t.campaign=?",(cid,)).fetchone()[0],"completed":not any(counts[k] for k in ("queued","running","interrupted")),"all_succeeded":counts["succeeded"]==planned}
    def integrity(self):
        bad=[]
        refs={r[0] for r in self.db.execute("SELECT blob FROM observations UNION SELECT sha FROM inputs")}
        for sha in refs:
            try: self.read_blob(sha)
            except (OSError,ValueError) as e: bad.append((sha,str(e)))
        return {"sqlite":[r[0] for r in self.db.execute("PRAGMA integrity_check")],"foreign_keys":[tuple(r) for r in self.db.execute("PRAGMA foreign_key_check")],"corrupt":bad,"orphans":sorted(p.name for p in self.blobs.iterdir() if p.name not in refs)}


def restore_project(source,destination):
    """Restore a verified snapshot to a new directory; never overwrite existing work."""
    source=Path(source)
    if not (source/"project.sqlite").is_file() or not (source/"blobs").is_dir():
        raise ValueError("source is not a project snapshot")
    with Project(source) as snapshot:
        return snapshot.backup(destination)
