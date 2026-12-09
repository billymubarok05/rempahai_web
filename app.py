from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps

app = Flask(__name__)
app.secret_key = "rempah-ai-dev-key-change-this"

INGREDIENTS = [
    {"name":"Ayam","image":"https://images.unsplash.com/photo-1604503468506-a8da13d82791?auto=format&fit=crop&w=500&q=85","category":"Protein"},
    {"name":"Telur","image":"https://images.unsplash.com/photo-1506976785307-8732e854ad03?auto=format&fit=crop&w=500&q=85","category":"Protein"},
    {"name":"Bawang","image":"https://images.unsplash.com/photo-1508747703725-719777637510?auto=format&fit=crop&w=500&q=85","category":"Bumbu"},
    {"name":"Cabai","image":"https://images.unsplash.com/photo-1588252303782-cb80119abd6d?auto=format&fit=crop&w=500&q=85","category":"Bumbu"},
    {"name":"Ikan","image":"https://images.unsplash.com/photo-1510130387422-82bed34b37e9?auto=format&fit=crop&w=500&q=85","category":"Protein"},
    {"name":"Bayam","image":"https://images.unsplash.com/photo-1576045057995-568f588f82fb?auto=format&fit=crop&w=500&q=85","category":"Sayuran"},
    {"name":"Kentang","image":"https://images.unsplash.com/photo-1518977676601-b53f82aba655?auto=format&fit=crop&w=500&q=85","category":"Sayuran"},
    {"name":"Tempe","image":"https://images.unsplash.com/photo-1625938145744-e380515399bf?auto=format&fit=crop&w=500&q=85","category":"Protein"},
]
RECIPES = [
    {"id":1,"name":"Ayam kecap","time":30,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=900&q=85","desc":"Ayam kecap dengan cita rasa manis gurih yang selalu jadi favorit keluarga. Cocok untuk makan siang maupun malam.","ingredients":["500 gram ayam","4 sdm kecap manis","5 siung bawang merah","1 sdm kecap asin","3 siung bawang putih","garam secukupnya","2 buah cabai merah","minyak untuk menumis"],"steps":["Tumis bawang merah dan bawang putih hingga harum.","Masukkan ayam, masak hingga berubah warna.","Tambahkan kecap manis, kecap asin, dan cabai.","Masak hingga bumbu meresap dan ayam matang.","Sajikan selagi hangat."]},
    {"id":2,"name":"Ayam balado","time":35,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=900&q=85","desc":"Ayam dengan sambal balado merah yang pedas, harum, dan menggugah selera.","ingredients":["500 gram ayam","8 cabai merah","5 siung bawang merah","3 siung bawang putih","1 buah tomat","garam secukupnya"],"steps":["Goreng ayam hingga matang.","Haluskan cabai, bawang, dan tomat.","Tumis bumbu hingga matang dan harum.","Masukkan ayam, aduk sampai terbalut sambal.","Koreksi rasa lalu sajikan."]},
    {"id":3,"name":"Ayam Rica-Rica","time":30,"difficulty":"mudah","servings":4,"category":"Pedas","image":"https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?auto=format&fit=crop&w=900&q=85","desc":"Olahan ayam khas Nusantara dengan bumbu rempah dan sensasi pedas segar.","ingredients":["600 gram ayam","10 cabai rawit","6 siung bawang merah","3 siung bawang putih","2 batang serai","daun jeruk secukupnya"],"steps":["Tumis bumbu halus bersama serai dan daun jeruk.","Masukkan potongan ayam dan aduk rata.","Tambahkan sedikit air dan bumbui.","Masak sampai ayam empuk dan bumbu meresap.","Sajikan dengan nasi hangat."]},
    {"id":4,"name":"Ayam Cabai Ijo","time":25,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.unsplash.com/photo-1562967914-608f82629710?auto=format&fit=crop&w=900&q=85","desc":"Ayam gurih berpadu sambal cabai hijau yang segar dan nikmat.","ingredients":["500 gram ayam","10 cabai hijau","5 siung bawang merah","2 siung bawang putih","1 buah jeruk limau","garam secukupnya"],"steps":["Goreng ayam hingga kecokelatan.","Rebus cabai dan bawang sebentar.","Ulek kasar bumbu hijau.","Tumis sambal, lalu masukkan ayam.","Beri perasan jeruk limau dan sajikan."]},
    {"id":5,"name":"Ayam Goreng Bawang","time":40,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.unsplash.com/photo-1626645738196-c2a7c87a8f58?auto=format&fit=crop&w=900&q=85","desc":"Ayam goreng berbumbu bawang yang renyah di luar dan juicy di dalam.","ingredients":["700 gram ayam","8 siung bawang putih","1 sdt ketumbar","garam secukupnya","minyak goreng"],"steps":["Marinasi ayam dengan bawang dan bumbu.","Diamkan selama 20 menit.","Ungkep ayam sampai empuk.","Goreng hingga keemasan dan renyah.","Sajikan dengan sambal favorit."]},
    {"id":6,"name":"Ayam Suwir Pedas","time":20,"difficulty":"mudah","servings":2,"category":"Pedas","image":"https://images.unsplash.com/photo-1603133872878-684f208fb84b?auto=format&fit=crop&w=900&q=85","desc":"Ayam suwir praktis dengan bumbu pedas, cocok untuk lauk sehari-hari.","ingredients":["300 gram ayam rebus","6 cabai merah","4 siung bawang merah","2 siung bawang putih","1 lembar daun salam"],"steps":["Suwir ayam yang sudah direbus.","Haluskan cabai dan bawang.","Tumis bumbu sampai harum.","Masukkan ayam suwir dan aduk rata.","Masak sebentar lalu sajikan."]},
]
ARTICLES = [
    {"category":"Tips memasak","title":"5 Cara Menyimpan Cabai agar Tidak Busuk","image":"https://images.unsplash.com/photo-1588252303782-cb80119abd6d?auto=format&fit=crop&w=700&q=85","date":"10 Sep 2026"},
    {"category":"Kuliner Indonesia","title":"Mengenal Rempah Khas Indonesia yang Mendunia","image":"https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=700&q=85","date":"08 Sep 2026"},
    {"category":"Tips dapur","title":"Cara Membuat Ayam Goreng Krispi","image":"https://images.unsplash.com/photo-1626645738196-c2a7c87a8f58?auto=format&fit=crop&w=700&q=85","date":"05 Sep 2026"},
    {"category":"Info bahan","title":"Manfaat Bawang untuk Kesehatan","image":"https://images.unsplash.com/photo-1508747703725-719777637510?auto=format&fit=crop&w=700&q=85","date":"04 Sep 2026"},
    {"category":"Inspirasi resep","title":"7 Ide Masakan dari Telur dan Bawang","image":"https://images.unsplash.com/photo-1506976785307-8732e854ad03?auto=format&fit=crop&w=700&q=85","date":"01 Sep 2026"},
    {"category":"Kuliner Indonesia","title":"Kuliner Nusantara yang Wajib Dicoba","image":"https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=700&q=85","date":"29 Agu 2026"},
]

def get_favorites():
    return session.get("favorites", [])

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            flash("Silakan masuk terlebih dahulu untuk menggunakan fitur ini.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_globals():
    return {"current_user": session.get("user"), "favorite_ids": get_favorites()}

@app.route("/")
def home():
    return render_template("home.html", recipes=RECIPES[:3], ingredients=INGREDIENTS[:6])

@app.route("/bahan")
def bahan():
    q = request.args.get("q", "").strip().lower()
    items = [i for i in INGREDIENTS if q in i["name"].lower()] if q else INGREDIENTS
    return render_template("bahan.html", ingredients=items, query=request.args.get("q", ""))

@app.route("/resep")
def resep():
    q = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "Semua")
    items = RECIPES
    if q: items = [r for r in items if q in r["name"].lower() or q in r["desc"].lower()]
    if category != "Semua": items = [r for r in items if r["category"] == category]
    selected = request.args.getlist("bahan")
    if selected:
        items = [r for r in items if any(s.lower() in " ".join(r["ingredients"]).lower() for s in selected)]
    return render_template("resep.html", recipes=items, query=request.args.get("q",""), category=category)

@app.route("/resep/<int:recipe_id>")
def detail_resep(recipe_id):
    recipe = next((r for r in RECIPES if r["id"] == recipe_id), None)
    if not recipe: return redirect(url_for("resep"))
    return render_template("detail_resep.html", recipe=recipe)

@app.route("/favorite/<int:recipe_id>", methods=["POST"])
def favorite(recipe_id):
    favorites = get_favorites()
    if recipe_id in favorites: favorites.remove(recipe_id)
    else: favorites.append(recipe_id)
    session["favorites"] = favorites
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return {"saved": recipe_id in favorites}
    return redirect(request.referrer or url_for("resep"))

@app.route("/artikel")
def artikel():
    q = request.args.get("q", "").lower()
    items = [a for a in ARTICLES if q in (a["title"] + a["category"]).lower()] if q else ARTICLES
    return render_template("artikel.html", articles=items, query=request.args.get("q",""))

@app.route("/tentang")
def tentang():
    return render_template("tentang.html")

@app.route("/masuk", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip()
        password = request.form.get("password","")
        if email and password:
            session["user"] = {"name": email.split("@")[0].replace(".", " ").title(), "email": email}
            flash("Berhasil masuk. Selamat datang kembali!", "success")
            return redirect(url_for("home"))
        flash("Email dan kata sandi wajib diisi.", "error")
    return render_template("auth.html", mode="login")

@app.route("/daftar", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip()
        password = request.form.get("password","")
        if name and email and password:
            session["user"] = {"name": name, "email": email}
            flash("Akun demo berhasil dibuat. Selamat bergabung!", "success")
            return redirect(url_for("home"))
        flash("Lengkapi semua kolom terlebih dahulu.", "error")
    return render_template("auth.html", mode="register")

@app.route("/profil")
@login_required
def profil():
    favorites = [r for r in RECIPES if r["id"] in get_favorites()]
    return render_template("profil.html", favorites=favorites)

@app.route("/keluar")
def logout():
    session.pop("user", None)
    flash("Anda telah keluar dari akun.", "info")
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)
