import importlib.metadata as md
import os,platform,sys,struct

def doctor():
    required={"numpy":"2.2.6","scipy":"1.15.3","pydantic":"2.11.7","matplotlib":"3.10.3"}
    found={}
    for name in required:
        try: found[name]=md.version(name)
        except md.PackageNotFoundError: found[name]=None
    supported=sys.version_info[:2] in ((3,11),(3,12)) and platform.system() in ("Windows","Linux") and struct.calcsize("P")==8 and platform.machine().lower() in ("x86_64","amd64")
    return {"python":sys.version,"platform":platform.platform(),"machine":platform.machine(),
        "bit_generator":"PCG64","dependencies":found,"expected":required,
        "thread_settings":{k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")},
        "supported_runtime":supported,"ok":supported and found==required}
