gitignore = """__pycache__/
*.py[cod]
.env
*.db
storage/database/*.db
storage/anime/*
!storage/anime/.gitkeep
seed_demo.py
fix_anime1.py
build_index.py
"""

procfile = "web: gunicorn run:app --workers 2 --timeout 120\n"

runtime_txt = "python-3.13.2\n"

with open(".gitignore", "w", encoding="utf-8") as f:
    f.write(gitignore)

with open("Procfile", "w", encoding="utf-8") as f:
    f.write(procfile)

with open("runtime.txt", "w", encoding="utf-8") as f:
    f.write(runtime_txt)

with open("requirements.txt", "r", encoding="utf-8") as f:
    reqs = f.read()

if "gunicorn" not in reqs.lower():
    with open("requirements.txt", "a", encoding="utf-8") as f:
        f.write("\ngunicorn\n")

print("FICHIERS RENDER PREPARES")