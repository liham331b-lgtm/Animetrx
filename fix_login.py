import os

path = "app/routes/admin.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

old_block = """        valid_user = current_app.config["ADMIN_USERNAME"]
    valid_hash = current_app.config["ADMIN_PASSWORD_HASH"]
    if username == valid_user and valid_hash and check_password_hash(valid_hash, password):"""

new_block = """        valid_user = current_app.config.get("ADMIN_USERNAME") or os.environ.get("ADMIN_USERNAME", "")
    plain_pw = current_app.config.get("ADMIN_PASSWORD") or os.environ.get("ADMIN_PASSWORD", "")
    valid_hash = current_app.config.get("ADMIN_PASSWORD_HASH") or os.environ.get("ADMIN_PASSWORD_HASH", "")
    pw_ok = (password == plain_pw) if plain_pw else (bool(valid_hash) and check_password_hash(valid_hash, password))
    if username == valid_user and pw_ok:"""

if old_block in content:
    content = content.replace(old_block, new_block, 1)
if "import os" not in content:
    content = "import os\n" + content

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("ADMIN.PY MIS A JOUR")