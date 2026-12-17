
import os,secrets,json
from pathlib import Path
from functools import wraps
from datetime import datetime
from flask import Flask,request,session,redirect,url_for,render_template_string,send_from_directory,abort,flash
from werkzeug.utils import secure_filename

BASE=Path(__file__).resolve().parent
DATA=BASE/"gallery_data"; DATA.mkdir(exist_ok=True)
META=DATA/"folders.json"
app=Flask(__name__)

# Define the administrator decorator before any route uses @admin_only.
def admin_only(fn):
 @wraps(fn)
 def w(*a,**k):
  if not session.get("admin"): return redirect("/admin/login")
  return fn(*a,**k)
 return w

app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY"),MAX_CONTENT_LENGTH=40*1024*1024,
 SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",SESSION_COOKIE_SECURE=os.environ.get("RENDER","")=="true")
USER=os.environ.get("JIWHALA_USERNAME"); PASS=os.environ.get("JIWHALA_PASSWORD")
if not app.config["SECRET_KEY"] or not USER or not PASS: raise RuntimeError("Set SECRET_KEY, JIWHALA_USERNAME and JIWHALA_PASSWORD in Render.")
ALLOWED={".jpg",".jpeg",".png",".gif",".webp",".pdf",".txt",".doc",".docx",".ppt",".pptx",".xls",".xlsx"}
IMAGES={".jpg",".jpeg",".png",".gif",".webp"}; MAX=20*1024*1024

def folders():
 try: return json.loads(META.read_text()) 
 except: return {}
def save(d): META.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def files(fid):
 if fid not in folders(): abort(404)
 p=DATA/fid; out=[]
 for f in p.iterdir():
  if f.is_file() and f.suffix.lower() in ALLOWED:
   s=f.stat();out.append({"name":f.name,"ext":f.suffix.lower(),"size":s.st_size,"date":datetime.fromtimestamp(s.st_mtime).strftime("%d-%m-%Y %H:%M")})
 return sorted(out,key=lambda x:x["date"],reverse=True)
def csrf():
 a=session.get("csrf","");b=request.form.get("csrf_token","")
 return bool(a and b and secrets.compare_digest(a,b))

CSS="""@import url('https://fonts.googleapis.com/css2?family=Pacifico&family=Inter:wght@400;600;700&display=swap');*{box-sizing:border-box}body{margin:0;background:#f1f4f8;color:#17283b;font-family:Inter,Arial}header{background:linear-gradient(120deg,#10243d,#244e70);color:white;padding:22px 16px}.top{max-width:1180px;margin:auto;display:flex;justify-content:space-between;align-items:center;gap:12px}.brand{font:clamp(38px,7vw,62px) Pacifico,cursive;color:white;text-decoration:none;line-height:1.4}.line{height:6px;width:min(360px,78vw);border-radius:8px;background:linear-gradient(90deg,#d6b36a,#f5e7c7,#d6b36a)}.tag{letter-spacing:1.6px;font-size:13px}main{max-width:1180px;margin:25px auto;padding:0 15px}.panel{background:white;border:1px solid #dce4ec;border-radius:15px;padding:19px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}.folder,.card{background:white;border:1px solid #dbe3eb;border-radius:13px;overflow:hidden;color:#173b5b;text-decoration:none}.art,.thumb{height:150px;background:linear-gradient(135deg,#dce8f1,#f4e8ce);display:grid;place-items:center;font-size:48px}.thumb{height:155px;background:#e8eef4}.thumb img{width:100%;height:100%;object-fit:cover}.info{padding:10px}.name{font-size:13px;font-weight:700;overflow-wrap:anywhere;min-height:34px}.muted{font-size:12px;color:#718196}.btn,button{border:0;border-radius:8px;padding:10px 13px;font-size:13px;font-weight:700;text-decoration:none;display:inline-flex;justify-content:center;cursor:pointer}.blue{background:#e5f0fa;color:#205b8d}.green{background:#286348;color:white}.red{background:#a83232;color:white}.light{background:#ffffff20;color:white;border:1px solid #ffffff70}.actions{display:flex;gap:7px;flex-wrap:wrap;margin-top:8px}input,select{width:100%;padding:12px;border:1px solid #cbd6e1;border-radius:8px;margin:7px 0 14px}label{font-weight:600;font-size:13px}.notice{background:#fff8e8;color:#6b5a30;padding:11px;border-radius:8px;font-size:12px;margin:12px 0}.viewtop{display:flex;justify-content:space-between;align-items:center;gap:10px}.viewer{background:#111c29;border-radius:12px;min-height:300px;padding:12px;display:grid;place-items:center}.viewer img{max-width:100%;max-height:75vh;object-fit:contain}.viewer iframe{width:100%;height:75vh;border:0;background:white}.flash{background:#edf7ef;padding:10px;border-radius:8px;margin:10px 0}@media(max-width:650px){.grid{gap:7px}.art{height:90px;font-size:34px}.thumb{height:95px}.info{padding:7px}.name{font-size:11px}.btn,button{font-size:11px;padding:8px 9px}}"""
HEAD="""<header><div class="top"><div><a class="brand" href="/">Jiwhala</a><div class="line"></div><p class="tag">PHOTO & DOCUMENT GALLERY</p></div>{% if admin %}<a class="btn light" href="/admin">Admin</a>{% else %}<a class="btn light" href="/admin/login">Admin login</a>{% endif %}</div></header>"""
def page(title,body):
 return "<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>"+title+"</title><style>"+CSS+"</style></head><body>"+HEAD+body+"</body></html>"
@app.get("/")
def home():
 fs=[{"id":i,"name":v["name"],"icon":v.get("icon","📁"),"count":len(files(i))} for i,v in folders().items() if (DATA/i).is_dir()]
 body="""<main><section class=panel><h2>Gallery folders</h2><p class=muted>Choose a collection. Everyone can view and download; only the administrator can manage folders and files.</p><div class=grid>{% for f in fs %}<a class=folder href="/gallery/{{f.id}}"><div class=art>{{f.icon}}</div><div class=info><b>{{f.name}}</b><p class=muted>{{f.count}} items</p></div></a>{% else %}<p>No folders yet.</p>{% endfor %}</div></section></main>"""
 return render_template_string(page("Jiwhala Gallery",body),fs=fs,admin=bool(session.get("admin")))
@app.get("/gallery/<fid>")
def gallery(fid):
 fd=folders().get(fid)
 if not fd: abort(404)
 body="""<main><section class=panel><p><a href="/">← All folders</a></p><h2>{{fd.name}}</h2><p class=muted>Tap an item to choose View or Download.</p><div class=grid>{% for f in fs %}<a class=card href="/item/{{fid}}/{{f.name|urlencode}}"><div class=thumb>{% if f.ext in imgs %}<img src="/raw/{{fid}}/{{f.name|urlencode}}" loading=lazy>{% else %}📄{% endif %}</div><div class=info><div class=name>{{f.name}}</div><p class=muted>{{(f.size/1024)|round(1)}} KB</p><span class="btn blue">Open options</span></div></a>{% else %}<p>Folder is empty.</p>{% endfor %}</div></section></main>"""
 return render_template_string(page(fd["name"],body),fd=fd,fs=files(fid),fid=fid,imgs=IMAGES,admin=bool(session.get("admin")))
@app.get("/item/<fid>/<path:name>")
def item(fid,name):
 fs=folders()
 if fid not in fs: abort(404)
 n=secure_filename(name)
 if n!=name or not (DATA/fid/n).is_file(): abort(404)
 ext=Path(n).suffix.lower()
 body="""<main><section class=panel><div class=viewtop><div><a href="/gallery/{{fid}}">← Back to folder</a><h2>{{name}}</h2></div><a class="btn blue" href="/download/{{fid}}/{{name|urlencode}}">⬇ Download</a></div><div class=viewer>{% if ext in imgs %}<img src="/raw/{{fid}}/{{name|urlencode}}">{% elif ext=='.pdf' %}<iframe src="/raw/{{fid}}/{{name|urlencode}}"></iframe>{% else %}<div style="color:white;text-align:center">Preview unavailable for this file type.<br><br><a class="btn blue" href="/download/{{fid}}/{{name|urlencode}}">Download</a></div>{% endif %}</div></section></main>"""
 return render_template_string(page(n,body),fid=fid,name=n,ext=ext,imgs=IMAGES,admin=bool(session.get("admin")))
@app.get("/raw/<fid>/<path:name>")
def raw(fid,name):
 if fid not in folders(): abort(404)
 n=secure_filename(name)
 if n!=name or Path(n).suffix.lower() not in ALLOWED or not (DATA/fid/n).is_file(): abort(404)
 return send_from_directory(DATA/fid,n)
@app.get("/download/<fid>/<path:name>")
def download(fid,name):
 if fid not in folders(): abort(404)
 n=secure_filename(name)
 if n!=name or Path(n).suffix.lower() not in ALLOWED or not (DATA/fid/n).is_file(): abort(404)
 return send_from_directory(DATA/fid,n,as_attachment=True,download_name=n)
@app.get("/admin/login")
def login():
 session.setdefault("csrf",secrets.token_urlsafe(32))
 body="""<main><section class=panel style="max-width:440px;margin:auto"><h2>Administrator login</h2>{% for m in get_flashed_messages() %}<p>{{m}}</p>{% endfor %}<form method=post><input type=hidden name=csrf_token value="{{csrf}}"><label>Username</label><input name=username required><label>Password</label><input type=password name=password required><button class=green>Sign in</button></form></section></main>"""
 return render_template_string(page("Admin Login",body),csrf=session["csrf"],admin=False)
@app.post("/admin/login")
def login_post():
 if not csrf(): abort(400)
 if secrets.compare_digest(request.form.get("username",""),USER) and secrets.compare_digest(request.form.get("password",""),PASS):
  session.clear();session["admin"]=True;session["csrf"]=secrets.token_urlsafe(32);return redirect("/admin")
 flash("Incorrect username or password.");return redirect("/admin/login")
@app.get("/admin")
@admin_only
def admin():
 fs=[{"id":i,"name":v["name"],"icon":v.get("icon","📁"),"count":len(files(i))} for i,v in folders().items()]
 body="""<main><section class=panel><div class=viewtop><h2>Admin gallery management</h2><form method=post action=/admin/logout><input type=hidden name=csrf_token value="{{csrf}}"><button class=blue>Sign out</button></form></div>{% for m in get_flashed_messages() %}<p class=flash>{{m}}</p>{% endfor %}<h3>Create folder</h3><form method=post action=/admin/folder/create><input type=hidden name=csrf_token value="{{csrf}}"><label>Folder name</label><input name=folder_name placeholder="Family, Personal, Village" required><label>Folder icon</label><select name=icon><option>📁</option><option>👨‍👩‍👧‍👦</option><option>🙂</option><option>🏡</option><option>🌄</option></select><button class=green>Create folder</button></form><h3>Existing folders</h3><div class=grid>{% for f in fs %}<div class=folder><div class=art>{{f.icon}}</div><div class=info><b>{{f.name}}</b><p class=muted>{{f.count}} items</p><div class=actions><a class="btn blue" href="/admin/folder/{{f.id}}">Manage</a><form method=post action="/admin/folder/delete/{{f.id}}" onsubmit="return confirm('Delete folder and all contents?')"><input type=hidden name=csrf_token value="{{csrf}}"><button class=red>Delete</button></form></div></div></div>{% endfor %}</div></section></main>"""
 return render_template_string(page("Jiwhala Admin",body),fs=fs,csrf=session["csrf"],admin=True)
@app.post("/admin/logout")
@admin_only
def logout():
 if not csrf(): abort(400)
 session.clear();return redirect("/")
@app.post("/admin/folder/create")
@admin_only
def create():
 if not csrf(): abort(400)
 name=request.form.get("folder_name","").strip()
 if not name or len(name)>50: flash("Folder name must be 1–50 characters.");return redirect("/admin")
 fid=secrets.token_hex(8);(DATA/fid).mkdir()
 d=folders();d[fid]={"name":name,"icon":request.form.get("icon","📁")};save(d);flash("Folder created.");return redirect("/admin")
@app.post("/admin/folder/delete/<fid>")
@admin_only
def folder_delete(fid):
 if not csrf(): abort(400)
 d=folders()
 if fid not in d: abort(404)
 p=DATA/fid
 for x in p.iterdir():
  if x.is_file():x.unlink()
 p.rmdir();del d[fid];save(d);flash("Folder and contents deleted.");return redirect("/admin")
@app.get("/admin/folder/<fid>")
@admin_only
def manage(fid):
 d=folders()
 if fid not in d: abort(404)
 body="""<main><section class=panel><p><a href=/admin>← Admin</a></p><h2>Manage {{fd.name}}</h2><form method=post enctype=multipart/form-data action="/admin/folder/{{fid}}/upload"><input type=hidden name=csrf_token value="{{csrf}}"><label>Upload photos or documents (20 MB each)</label><input type=file name=files multiple required><button class=green>Upload selected files</button></form><div class=grid>{% for f in fs %}<div class=card><div class=thumb>{% if f.ext in imgs %}<img src="/raw/{{fid}}/{{f.name}}">{% else %}📄{% endif %}</div><div class=info><div class=name>{{f.name}}</div><form method=post action="/admin/item/delete/{{fid}}/{{f.name|urlencode}}"><input type=hidden name=csrf_token value="{{csrf}}"><button class=red>Delete item</button></form></div></div>{% endfor %}</div></section></main>"""
 return render_template_string(page("Manage Folder",body),fd=d[fid],fid=fid,fs=files(fid),imgs=IMAGES,csrf=session["csrf"],admin=True)
@app.post("/admin/folder/<fid>/upload")
@admin_only
def upload(fid):
 if not csrf(): abort(400)
 if fid not in folders(): abort(404)
 count=0
 for f in request.files.getlist("files"):
  n=secure_filename(f.filename or "")
  if not n or Path(n).suffix.lower() not in ALLOWED:continue
  data=f.read(MAX+1)
  if not data or len(data)>MAX:continue
  dest=DATA/fid/n;stem,ext=dest.stem,dest.suffix;i=1
  while dest.exists():dest=DATA/fid/f"{stem}_{i}{ext}";i+=1
  dest.write_bytes(data);count+=1
 flash(f"Uploaded {count} item(s).");return redirect(f"/admin/folder/{fid}")
@app.post("/admin/item/delete/<fid>/<path:name>")
@admin_only
def delete_item(fid,name):
 if not csrf():abort(400)
 n=secure_filename(name)
 if n!=name or fid not in folders():abort(404)
 p=DATA/fid/n
 if p.is_file():p.unlink();flash("Item deleted.")
 return redirect(f"/admin/folder/{fid}")
@app.get("/health")
def health():return {"status":"ok"}
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.environ.get("PORT","8004")))
