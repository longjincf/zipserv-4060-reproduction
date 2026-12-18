from pathlib import Path
source=Path('run.py').read_text().replace("exe=root/('diagnostic'","exe=root/('traced'").replace("kind=='diag'","kind=='activity'").replace("'diag.diff','diag.log'","'diag.diff','diag.log','activity.diff','activity.h','activity.log'").replace("['cublas','libL_API'","['libcupti','cublas','libL_API'")
exec(compile(source,'run.py','exec'))
