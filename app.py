from flask import Flask, flash, g, render_template, request, redirect, session, url_for
from functools import wraps
from datetime import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3

app = Flask(__name__)
app.secret_key = "rempah-ai-dev-key-change-this"
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "rempah.db")
AVATAR_DIR = os.path.join(BASE_DIR, "static", "uploads", "avatars")
AVATAR_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
USER_ID_BASE = 10000
MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

def uses_ingredient(recipe, name):
    pattern = r'\b' + re.escape(name.lower()) + r'\b'
    return re.search(pattern, " ".join(recipe["ingredients"]).lower()) is not None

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
    {"id":7,"name":"Telur Balado","time":25,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/904089/pexels-photo-904089.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Telur balado dengan sambal merah pedas yang menggugah selera, cocok untuk lauk harian.","ingredients":["4 butir telur","8 cabai merah","4 siung bawang merah","2 siung bawang putih","1 buah tomat","garam secukupnya"],"steps":["Rebus telur sampai matang, lalu goreng sebentar.","Haluskan cabai, bawang, dan tomat.","Tumis sambal sampai matang dan harum.","Masukkan telur, aduk perlahan sampai terbalut.","Sajikan dengan nasi hangat."]},
    {"id":8,"name":"Ikan Goreng Bumbu","time":35,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/11118937/pexels-photo-11118937.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan goreng renyah dengan bumbu sederhana yang gurih, pas dengan sambal dan lalapan.","ingredients":["500 gram ikan","4 siung bawang putih","1 sdt ketumbar","2 buah cabai merah","garam secukupnya","minyak goreng"],"steps":["Bersihkan ikan dan lumuri dengan bumbu halus.","Diamkan selama 15 menit agar bumbu meresap.","Goreng ikan sampai matang keemasan.","Sajikan dengan sambal dan lalapan segar."]},
    {"id":9,"name":"Sayur Bayam Bening","time":20,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/31779546/pexels-photo-31779546.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sayur bayam bening segar dan ringan, sayur rumahan yang selalu pas untuk makan siang.","ingredients":["1 ikat bayam","500 ml air","4 siung bawang putih","1 sdt kaldu jamur","garam secukupnya"],"steps":["Didihkan air, lalu masukkan bawang putih iris.","Masukkan bayam, masak sebentar sampai layu.","Bumbui dengan kaldu jamur dan garam.","Angkat dan sajikan selagi hangat."]},
    {"id":10,"name":"Kentang Goreng Bumbu","time":30,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/2741461/pexels-photo-2741461.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Kentang goreng renyah dengan bumbu gurih, camilan favorit semua umur.","ingredients":["3 buah kentang","2 siung bawang putih","1 sdt ketumbar","garam secukupnya","minyak goreng"],"steps":["Kupas dan potong kentang sesuai selera.","Rendam sebentar lalu tiriskan.","Goreng sampai keemasan dan renyah.","Taburi bumbu, sajikan selagi hangat."]},
    {"id":11,"name":"Tempe Orek Pedas","time":20,"difficulty":"mudah","servings":2,"category":"Pedas","image":"https://images.pexels.com/photos/37079586/pexels-photo-37079586.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tempe orek pedas manis yang gurih, lauk praktis dari bahan sederhana di dapur.","ingredients":["200 gram tempe","6 cabai merah","3 siung bawang merah","2 sdm kecap manis","garam secukupnya"],"steps":["Potong tempe dadu lalu goreng setengah matang.","Tumis cabai dan bawang sampai harum.","Masukkan tempe, kecap manis, dan sedikit air.","Masak sampai bumbu meresap, sajikan."]},
    {"id":12,"name":"Ikan Balado","time":35,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/10911363/pexels-photo-10911363.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan goreng bersambal balado merah yang pedas dan menggugah selera.","ingredients":["500 gram ikan","8 cabai merah","4 siung bawang merah","2 siung bawang putih","1 buah tomat","garam secukupnya"],"steps":["Goreng ikan sampai matang dan tiriskan.","Haluskan cabai, bawang, dan tomat.","Tumis sambal sampai matang dan harum.","Masukkan ikan, aduk perlahan sampai terbalut.","Sajikan dengan nasi hangat."]},
    {"id":13,"name":"Ikan Bakar Bumbu","time":40,"difficulty":"sedang","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/10917524/pexels-photo-10917524.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan bakar berbumbu kecap yang harum, pas untuk makan malam keluarga.","ingredients":["500 gram ikan","5 siung bawang merah","3 siung bawang putih","2 sdm kecap manis","1 sdt ketumbar","garam secukupnya"],"steps":["Lumuri ikan dengan bumbu halus dan kecap.","Diamkan selama 30 menit agar meresap.","Bakar ikan sambil diolesi bumbu berulang.","Balik ikan agar matang merata.","Sajikan dengan sambal dan lalapan."]},
    {"id":14,"name":"Ikan Asam Pedas","time":40,"difficulty":"sedang","servings":4,"category":"Pedas","image":"https://images.pexels.com/photos/11315257/pexels-photo-11315257.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan kuah asam pedas yang segar dan menghangatkan badan.","ingredients":["600 gram ikan","6 cabai merah","4 siung bawang merah","2 siung bawang putih","1 buah tomat","2 sdm air asam","garam secukupnya"],"steps":["Rebus air bersama bumbu halus sampai mendidih.","Masukkan ikan dan air asam.","Tambahkan tomat, masak sampai ikan matang.","Koreksi rasa, sajikan selagi hangat."]},
    {"id":15,"name":"Pepes Ikan","time":45,"difficulty":"sedang","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/12349154/pexels-photo-12349154.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Pepes ikan beraroma rempah, dibungkus daun pisang lalu dikukus.","ingredients":["500 gram ikan","5 siung bawang merah","2 siung bawang putih","4 cabai merah","1 buah tomat","daun pisang secukupnya"],"steps":["Haluskan bumbu lalu campur dengan ikan.","Bumbui dengan garam dan aduk rata.","Bungkus ikan dengan daun pisang.","Kukus sampai matang kurang lebih 30 menit.","Sajikan hangat."]},
    {"id":16,"name":"Ikan Woku","time":40,"difficulty":"sedang","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/12829694/pexels-photo-12829694.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan woku khas Manado dengan bumbu rempah pedas dan harum.","ingredients":["500 gram ikan","8 cabai merah","5 siung bawang merah","3 siung bawang putih","2 batang serai","daun kemangi secukupnya"],"steps":["Tumis bumbu halus bersama serai sampai harum.","Masukkan ikan dan sedikit air.","Masak sampai ikan matang dan bumbu mengental.","Tambahkan daun kemangi, aduk sebentar.","Sajikan dengan nasi putih."]},
    {"id":17,"name":"Ikan Goreng Sambal","time":35,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/13243817/pexels-photo-13243817.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan goreng renyah disiram sambal bawang yang pedas mantap.","ingredients":["500 gram ikan","6 cabai rawit","4 siung bawang merah","2 siung bawang putih","garam secukupnya","minyak goreng"],"steps":["Bersihkan ikan dan lumuri garam.","Goreng ikan sampai keemasan dan renyah.","Ulek kasar cabai dan bawang, tumis sebentar.","Siram sambal di atas ikan, sajikan."]},
    {"id":18,"name":"Sup Ikan","time":30,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/14786461/pexels-photo-14786461.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sup ikan bening yang ringan dan gurih, cocok untuk pemulih stamina.","ingredients":["500 gram ikan","4 siung bawang merah","2 siung bawang putih","1 buah wortel","1 liter air","garam secukupnya"],"steps":["Didihkan air bersama bawang iris.","Masukkan ikan dan wortel.","Masak sampai ikan dan wortel empuk.","Bumbui dengan garam, sajikan hangat."]},
    {"id":19,"name":"Ikan Kuah Kuning","time":35,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/15024352/pexels-photo-15024352.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan berkuah kuning kunyit yang gurih dan sedap.","ingredients":["500 gram ikan","5 siung bawang merah","3 siung bawang putih","1 sdt kunyit bubuk","2 batang serai","garam secukupnya"],"steps":["Tumis bawang dan kunyit sampai harum.","Masukkan air dan serai, didihkan.","Masukkan ikan, masak sampai matang.","Koreksi rasa lalu sajikan."]},
    {"id":20,"name":"Ikan Goreng Tepung","time":30,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/15954348/pexels-photo-15954348.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ikan goreng tepung yang renyah di luar dan lembut di dalam.","ingredients":["500 gram ikan","4 siung bawang putih","100 gram tepung bumbu","1 butir telur","garam secukupnya","minyak goreng"],"steps":["Lumuri ikan dengan bawang halus dan garam.","Campur tepung dengan telur sampai rata.","Baluri ikan dengan adonan tepung.","Goreng sampai keemasan, sajikan hangat."]},
    {"id":21,"name":"Tumis Bayam Bawang","time":15,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/1188749/pexels-photo-1188749.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tumis bayam sederhana dengan bawang putih yang harum, cepat dan sehat.","ingredients":["2 ikat bayam","5 siung bawang putih","2 siung bawang merah","1 sdt kaldu jamur","minyak untuk menumis"],"steps":["Tumis bawang sampai harum.","Masukkan batang bayam, aduk sebentar.","Masukkan daun bayam, masak sampai layu.","Bumbui kaldu jamur, sajikan."]},
    {"id":22,"name":"Sayur Bayam Tempe","time":25,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/12823120/pexels-photo-12823120.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sayur bayam bening dengan potongan tempe yang mengenyangkan.","ingredients":["1 ikat bayam","100 gram tempe","4 siung bawang putih","500 ml air","garam secukupnya"],"steps":["Didihkan air dengan bawang putih iris.","Masukkan tempe, masak beberapa menit.","Masukkan bayam, masak sampai layu.","Bumbui garam, sajikan hangat."]},
    {"id":23,"name":"Sayur Asem Bayam","time":30,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/13656392/pexels-photo-13656392.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sayur asem segar dengan bayam dan jagung yang menyegarkan.","ingredients":["1 ikat bayam","2 buah asam jawa","4 siung bawang merah","1 buah jagung manis","garam secukupnya"],"steps":["Rebus air bersama asam jawa dan bawang iris.","Masukkan jagung, masak sampai setengah empuk.","Masukkan bayam, masak sampai layu.","Bumbui garam dan gula, sajikan dingin atau hangat."]},
    {"id":24,"name":"Cah Bayam Telur","time":20,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/13995284/pexels-photo-13995284.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Cah bayam dengan telur orak arik, lauk praktis dalam hitungan menit.","ingredients":["2 ikat bayam","2 butir telur","4 siung bawang putih","1 cabai merah","minyak untuk menumis"],"steps":["Tumis bawang sampai harum.","Masukkan telur, orak arik sebentar.","Masukkan bayam dan cabai iris.","Masak sampai layu, sajikan."]},
    {"id":25,"name":"Sup Bayam Wortel","time":25,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/142520/pexels-photo-142520.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sup bayam dengan wortel yang ringan dan bergizi untuk keluarga.","ingredients":["1 ikat bayam","1 buah wortel","4 siung bawang putih","1 liter air","garam secukupnya"],"steps":["Didihkan air bersama bawang iris.","Masukkan wortel, masak sampai empuk.","Masukkan bayam, masak sebentar.","Bumbui garam, sajikan hangat."]},
    {"id":26,"name":"Plecing Bayam","time":20,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/19957370/pexels-photo-19957370.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Bayam rebus disiram sambal plecing yang pedas menyegarkan.","ingredients":["2 ikat bayam","6 cabai rawit","3 siung bawang merah","1 buah tomat","garam secukupnya"],"steps":["Rebus bayam sampai matang, tiriskan.","Ulek cabai, bawang, dan tomat.","Tumis sambal sebentar dengan sedikit garam.","Siram sambal di atas bayam."]},
    {"id":27,"name":"Bobor Bayam","time":30,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/20027095/pexels-photo-20027095.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Bobor bayam berkuah santan gurih, masakan rumahan yang menenangkan.","ingredients":["1 ikat bayam","100 gram tempe","4 siung bawang putih","200 ml santan","garam secukupnya"],"steps":["Rebus air bersama bawang putih halus.","Masukkan tempe, masak sampai matang.","Tuang santan, masak dengan api kecil.","Masukkan bayam, bumbui garam, sajikan."]},
    {"id":28,"name":"Bayam Jagung Manis","time":25,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/20517382/pexels-photo-20517382.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tumis bayam dengan jagung manis yang manis dan renyah.","ingredients":["2 ikat bayam","1 buah jagung manis","4 siung bawang putih","1 sdt kaldu jamur","minyak untuk menumis"],"steps":["Tumis bawang sampai harum.","Masukkan jagung, tumis sampai matang.","Masukkan bayam, aduk sampai layu.","Bumbui kaldu jamur, sajikan."]},
    {"id":29,"name":"Cah Bayam Saus Tiram","time":20,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/27396680/pexels-photo-27396680.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Cah bayam dengan saus tiram yang gurih dan cepat disajikan.","ingredients":["2 ikat bayam","2 sdm saus tiram","4 siung bawang putih","2 siung bawang merah","minyak untuk menumis"],"steps":["Tumis bawang sampai harum.","Masukkan saus tiram dan sedikit air.","Masukkan bayam, masak cepat sampai layu.","Sajikan selagi hangat."]},
    {"id":30,"name":"Kentang Balado","time":35,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/10338429/pexels-photo-10338429.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Kentang goreng bersambal balado yang pedas dan renyah.","ingredients":["3 buah kentang","8 cabai merah","4 siung bawang merah","1 buah tomat","garam secukupnya"],"steps":["Goreng kentang sampai keemasan, tiriskan.","Haluskan cabai, bawang, dan tomat.","Tumis sambal sampai matang.","Masukkan kentang, aduk sampai terbalut.","Sajikan sebagai lauk."]},
    {"id":31,"name":"Perkedel Kentang","time":30,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/13422423/pexels-photo-13422423.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Perkedel kentang lembut di dalam, renyah di luar, cocok untuk lauk.","ingredients":["3 buah kentang","1 butir telur","3 siung bawang merah","1 sdt lada bubuk","garam secukupnya"],"steps":["Rebus kentang sampai empuk, lalu haluskan.","Campur dengan telur kocok dan bumbu.","Bulat-bulatkan adonan.","Goreng sampai keemasan, sajikan."]},
    {"id":32,"name":"Sup Kentang Wortel","time":30,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/15754939/pexels-photo-15754939.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sup kentang wortel yang ringan dan mengenyangkan.","ingredients":["2 buah kentang","1 buah wortel","4 siung bawang merah","1 liter air","garam secukupnya"],"steps":["Didihkan air bersama bawang iris.","Masukkan kentang dan wortel potong.","Masak sampai semua empuk.","Bumbui garam, sajikan hangat."]},
    {"id":33,"name":"Sambal Goreng Kentang","time":35,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/18058377/pexels-photo-18058377.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sambal goreng kentang pedas gurih, lauk tahan lama di dapur.","ingredients":["3 buah kentang","6 cabai merah","4 siung bawang merah","1 buah tomat","garam secukupnya"],"steps":["Goreng kentang potong dadu sampai matang.","Haluskan cabai dan bawang.","Tumis bumbu bersama tomat sampai harum.","Masukkan kentang, aduk rata, sajikan."]},
    {"id":34,"name":"Kentang Mustofa","time":40,"difficulty":"sedang","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/19141541/pexels-photo-19141541.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Kentang mustofa renyah berbumbu manis pedas, camilan lauk favorit.","ingredients":["3 buah kentang","6 cabai merah","3 siung bawang merah","2 sdm gula merah","garam secukupnya"],"steps":["Iris kentang tipis, goreng sampai renyah.","Tumis bumbu halus bersama gula merah.","Masukkan kentang goreng, aduk cepat.","Dinginkan sampai bumbu set, sajikan."]},
    {"id":35,"name":"Gulai Kentang","time":45,"difficulty":"sedang","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/19297802/pexels-photo-19297802.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Gulai kentang berkuah santan gurih, masakan padang rumahan.","ingredients":["3 buah kentang","5 siung bawang merah","3 siung bawang putih","200 ml santan","1 sdt kunyit bubuk"],"steps":["Tumis bumbu halus sampai harum.","Masukkan air dan santan, didihkan.","Masukkan kentang, masak sampai empuk.","Koreksi rasa, sajikan dengan nasi."]},
    {"id":36,"name":"Kentang Kecap","time":25,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/20085552/pexels-photo-20085552.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Kentang tumis kecap manis yang gurih dan praktis.","ingredients":["3 buah kentang","4 siung bawang merah","2 sdm kecap manis","1 sdt ketumbar","minyak untuk menumis"],"steps":["Goreng kentang potong panjang sampai matang.","Tumis bawang sampai harum.","Masukkan kecap dan sedikit air.","Masukkan kentang, aduk sampai mengilap."]},
    {"id":37,"name":"Lodeh Kentang","time":40,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/20500490/pexels-photo-20500490.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Lodeh kentang berkuah santan gurih dengan sayuran sederhana.","ingredients":["2 buah kentang","5 siung bawang merah","2 cabai merah","200 ml santan","garam secukupnya"],"steps":["Tumis bawang dan cabai iris sampai layu.","Masukkan air dan santan, didihkan.","Masukkan kentang, masak sampai empuk.","Bumbui garam, sajikan hangat."]},
    {"id":38,"name":"Tumis Kentang Telur","time":20,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/20522413/pexels-photo-20522413.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tumis kentang dengan telur orak arik, lauk cepat untuk sehari-hari.","ingredients":["2 buah kentang","2 butir telur","3 siung bawang merah","1 cabai merah","minyak untuk menumis"],"steps":["Goreng kentang potong kecil sampai matang.","Orak arik telur, sisihkan.","Tumis bawang dan cabai sampai harum.","Masukkan kentang dan telur, aduk rata."]},
    {"id":39,"name":"Tempe Goreng","time":20,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/11115801/pexels-photo-11115801.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tempe goreng renyah berbumbu gurih, lauk praktis setiap hari.","ingredients":["200 gram tempe","4 siung bawang putih","1 sdt ketumbar","garam secukupnya","minyak goreng"],"steps":["Iris tempe, lumuri bumbu halus.","Diamkan 10 menit agar meresap.","Goreng sampai keemasan.","Sajikan dengan sambal."]},
    {"id":40,"name":"Tempe Bacem","time":40,"difficulty":"sedang","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/11669555/pexels-photo-11669555.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tempe bacem manis gurih yang dimasak sampai bumbu meresap.","ingredients":["200 gram tempe","4 siung bawang merah","3 sdm kecap manis","1 sdm gula merah","500 ml air"],"steps":["Rebus tempe bersama bawang halus, kecap, dan gula.","Masak dengan api kecil sampai air menyusut.","Goreng sebentar sampai kecokelatan.","Sajikan sebagai lauk."]},
    {"id":41,"name":"Tempe Kecap Manis","time":25,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/12676939/pexels-photo-12676939.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tempe ditumis kecap manis yang karamel dan menggugah selera.","ingredients":["200 gram tempe","3 siung bawang merah","2 siung bawang putih","2 sdm kecap manis","minyak untuk menumis"],"steps":["Goreng tempe setengah matang.","Tumis bawang sampai harum.","Masukkan kecap dan tempe, aduk rata.","Masak sampai mengilap, sajikan."]},
    {"id":42,"name":"Tempe Mendoan","time":20,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/14965274/pexels-photo-14965274.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tempe mendoan berbalut tepung bumbu yang lembut dan gurih.","ingredients":["200 gram tempe","100 gram tepung terigu","3 siung bawang putih","2 batang daun bawang","garam secukupnya"],"steps":["Campur tepung, bawang halus, daun bawang, dan air.","Celupkan tempe tipis ke adonan.","Goreng sebentar dengan minyak panas.","Sajikan hangat dengan sambal."]},
    {"id":43,"name":"Cah Tempe Petai","time":25,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/2377164/pexels-photo-2377164.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Cah tempe dengan petai dan sambal yang aromatik serta pedas.","ingredients":["150 gram tempe","1 petai","5 cabai rawit","3 siung bawang merah","1 sdm kecap manis"],"steps":["Goreng tempe setengah matang.","Tumis bawang dan cabai sampai harum.","Masukkan petai dan tempe, aduk rata.","Tambah kecap, masak sebentar, sajikan."]},
    {"id":44,"name":"Tempe Penyet","time":20,"difficulty":"mudah","servings":2,"category":"Pedas","image":"https://images.pexels.com/photos/28110905/pexels-photo-28110905.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tempe goreng dipenyet bersama sambal bawang yang pedas.","ingredients":["200 gram tempe","6 cabai rawit","4 siung bawang merah","1 buah tomat","garam secukupnya"],"steps":["Goreng tempe sampai keemasan.","Ulek cabai, bawang, dan tomat dengan garam.","Letakkan tempe di atas sambal, penyet.","Sajikan dengan nasi dan lalapan."]},
    {"id":45,"name":"Orak Arik Tempe Telur","time":25,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/3026805/pexels-photo-3026805.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Orak arik tempe dan telur yang gurih, lauk sederhana namun nikmat.","ingredients":["100 gram tempe","2 butir telur","4 siung bawang putih","1 cabai merah","minyak untuk menumis"],"steps":["Goreng tempe setengah matang, potong kecil.","Orak arik telur, sisihkan.","Tumis bawang dan cabai sampai harum.","Masukkan tempe dan telur, aduk rata."]},
    {"id":46,"name":"Telur Dadar Bawang","time":15,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/10756661/pexels-photo-10756661.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Telur dadar tebal dengan bawang yang harum, lauk cepat dan murah.","ingredients":["3 butir telur","3 siung bawang merah","2 batang daun bawang","garam secukupnya","minyak goreng"],"steps":["Kocok telur bersama bawang iris dan garam.","Panaskan minyak dengan api sedang.","Tuang telur, goreng sampai keemasan.","Balik agar matang merata, sajikan."]},
    {"id":47,"name":"Telur Ceplok Sambal","time":20,"difficulty":"mudah","servings":2,"category":"Pedas","image":"https://images.pexels.com/photos/11256670/pexels-photo-11256670.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Telur ceplok disiram sambal bawang yang pedas menggugah.","ingredients":["4 butir telur","6 cabai merah","4 siung bawang merah","1 buah tomat","garam secukupnya"],"steps":["Ceplok telur di wajan, sisihkan.","Haluskan cabai, bawang, dan tomat.","Tumis sambal sampai matang.","Siram sambal di atas telur, sajikan."]},
    {"id":48,"name":"Telur Bumbu Bali","time":25,"difficulty":"mudah","servings":3,"category":"Pedas","image":"https://images.pexels.com/photos/11288960/pexels-photo-11288960.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Telur berbumbu Bali yang pedas manis dan kaya rempah.","ingredients":["4 butir telur","6 cabai merah","4 siung bawang merah","2 siung bawang putih","1 buah tomat"],"steps":["Rebus telur, kupas, goreng sebentar.","Haluskan semua bumbu.","Tumis bumbu sampai harum dan mengental.","Masukkan telur, aduk perlahan, sajikan."]},
    {"id":49,"name":"Tumis Telur Tomat","time":15,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/1410235/pexels-photo-1410235.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Tumis telur dengan tomat yang segar, cocok untuk sarapan cepat.","ingredients":["3 butir telur","1 buah tomat","3 siung bawang merah","1 cabai merah","minyak untuk menumis"],"steps":["Tumis bawang sampai harum.","Masukkan tomat dan cabai, masak sebentar.","Tuang telur kocok, orak arik.","Bumbui garam, sajikan."]},
    {"id":50,"name":"Telur Mata Sapi Kecap","time":15,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/15125535/pexels-photo-15125535.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Telur mata sapi diguyur kecap manis gurih yang simpel.","ingredients":["2 butir telur","3 siung bawang merah","2 sdm kecap manis","1 cabai merah","minyak goreng"],"steps":["Goreng telur mata sapi, sisihkan.","Tumis bawang dan cabai iris sebentar.","Tambahkan kecap dan sedikit air.","Siram di atas telur, sajikan."]},
    {"id":51,"name":"Orak Arik Telur Sayur","time":20,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/16149475/pexels-photo-16149475.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Orak arik telur dengan sayuran potong, lauk ringan bergizi.","ingredients":["3 butir telur","2 siung bawang merah","1 buah wortel","1 cabai merah","minyak untuk menumis"],"steps":["Tumis bawang sampai harum.","Masukkan wortel iris, masak setengah empuk.","Tuang telur, orak arik bersama sayur.","Bumbui garam, sajikan."]},
    {"id":52,"name":"Telur Goreng Bumbu","time":20,"difficulty":"mudah","servings":2,"category":"Indonesia","image":"https://images.pexels.com/photos/16331112/pexels-photo-16331112.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Telur goreng berbumbu bawang dan ketumbar yang gurih.","ingredients":["3 butir telur","4 siung bawang putih","1 sdt ketumbar","garam secukupnya","minyak goreng"],"steps":["Haluskan bawang dan ketumbar.","Lumuri telur dengan bumbu, diamkan 10 menit.","Goreng dengan minyak panas sampai matang.","Sajikan dengan nasi hangat."]},
    {"id":53,"name":"Ayam Panggang Bumbu","time":45,"difficulty":"sedang","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/10172749/pexels-photo-10172749.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ayam panggang berbumbu kecap yang harum dan juicy.","ingredients":["600 gram ayam","5 siung bawang merah","3 siung bawang putih","2 sdm kecap manis","1 sdt ketumbar"],"steps":["Lumuri ayam dengan bumbu halus dan kecap.","Diamkan minimal 1 jam di kulkas.","Panggang sambil diolesi bumbu berulang.","Balik sampai matang merata, sajikan."]},
    {"id":54,"name":"Sup Ayam","time":40,"difficulty":"mudah","servings":4,"category":"Indonesia","image":"https://images.pexels.com/photos/12118977/pexels-photo-12118977.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Sup ayam bening yang hangat, klasik dan menenangkan.","ingredients":["500 gram ayam","4 siung bawang merah","2 siung bawang putih","1 buah wortel","1 liter air"],"steps":["Rebus ayam dengan bawang sampai berbusa, buang busanya.","Masukkan wortel, masak sampai empuk.","Bumbui garam dan lada.","Sajikan hangat dengan bawang goreng."]},
    {"id":55,"name":"Ayam Asam Manis","time":35,"difficulty":"mudah","servings":3,"category":"Indonesia","image":"https://images.pexels.com/photos/12118979/pexels-photo-12118979.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Ayam bersaus asam manis yang segar dan disukai semua umur.","ingredients":["500 gram ayam","4 siung bawang putih","2 sdm cuka","3 sdm gula pasir","1 cabai merah"],"steps":["Goreng ayam sampai keemasan.","Tumis bawang halus sampai harum.","Masukkan cuka, gula, dan sedikit air.","Masukkan ayam, aduk sampai saus mengental."]},
    {"id":56,"name":"Gulai Ayam","time":50,"difficulty":"sedang","servings":4,"category":"Pedas","image":"https://images.pexels.com/photos/12178045/pexels-photo-12178045.jpeg?auto=compress&cs=tinysrgb&w=900","desc":"Gulai ayam berkuah santan rempah yang kaya dan menggugah.","ingredients":["600 gram ayam","5 siung bawang merah","3 siung bawang putih","200 ml santan","1 sdt kunyit bubuk"],"steps":["Tumis bumbu halus sampai harum dan matang.","Masukkan ayam, aduk sampai berubah warna.","Tuang santan dan air, masak dengan api kecil.","Masak sampai ayam empuk dan kuah mengental."]},
]
ARTICLES = [
    {"id":1,"category":"Tips memasak","title":"5 Cara Menyimpan Cabai agar Tidak Busuk","image":"https://images.unsplash.com/photo-1588252303782-cb80119abd6d?auto=format&fit=crop&w=700&q=85","date":"10 Sep 2026","body":[
        "Cabai segar mudah sekali busuk jika disimpan sembarangan. Dengan beberapa langkah sederhana, cabai bisa bertahan hingga dua minggu lebih lama di rumah.",
        "Pertama, pilih cabai yang masih utuh tanpa luka atau lecet. Simpan di wadah berlubang atau kertas koran agar sirkulasi udara tetap jalan dan kelembapan tidak menumpuk.",
        "Kedua, simpan cabai di bagian paling dingin kulkas, bukan di pintu. Jangan mencucinya sebelum disimpan karena air mempercepat pembusukan.",
        "Ketiga, untuk cabai yang sudah dipotong, simpan dalam wadah tertutup dan habiskan dalam dua hari. Cabai kering bisa disimpan di suhu ruang dalam toples kedap udara."
    ]},
    {"id":2,"category":"Kuliner Indonesia","title":"Mengenal Rempah Khas Indonesia yang Mendunia","image":"https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=700&q=85","date":"08 Sep 2026","body":[
        "Indonesia dikenal sebagai negeri rempah sejak berabad-abad lalu. Rempah-rempah asli Nusantara seperti cengkeh, pala, dan kayu manis pernah menjadi komoditas paling berharga di dunia.",
        "Hingga hari ini, rempah Indonesia tetap digunakan di dapur-dapur seluruh dunia. Cengkeh dari Maluku, lada dari Lampung, dan vanili dari Jawa Timur menjadi ekspor unggulan yang dikenal kualitasnya.",
        "Selain memberi cita rasa, banyak rempah Indonesia yang tradisional dipercaya punya khasiat kesehatan. Kunyit, jahe, dan temulawak misalnya, sering diolah menjadi minuman hangat penambah daya tahan tubuh.",
        "Mengenal rempah berarti mengenal khazanah dapur Indonesia. Mulai dari bumbu dasar seperti bawang dan cabai hingga rempah langka, semuanya membentuk identitas masakan Nusantara."
    ]},
    {"id":3,"category":"Tips dapur","title":"Cara Membuat Ayam Goreng Krispi","image":"https://images.unsplash.com/photo-1626645738196-c2a7c87a8f58?auto=format&fit=crop&w=700&q=85","date":"05 Sep 2026","body":[
        "Ayam goreng krispi yang renyah luar dalam bukan hal sulit asalkan tahu rahasianya. Kuncinya ada pada marinasi, adonan tepung, dan suhu minyak.",
        "Marinasi ayam minimal satu jam dengan bawang putih, garam, lada, dan sedikit susu cair. Susu membantu daging empuk sekaligus membuat tepung menempel sempurna.",
        "Untuk adonan, campur tepung terigu dengan tepung maizena dan bumbu bubuk. Celupkan ayam ke air es lalu gulingkan ke tepung dua kali agar lapisan kriuknya tebal dan bertekstur.",
        "Goreng dengan minyak panas sedang dan jangan terlalu penuh supaya suhu minyak tetap stabil. Angkat, tiriskan, dan sajikan selagi hangat untuk hasil paling krispi."
    ]},
    {"id":4,"category":"Info bahan","title":"Manfaat Bawang untuk Kesehatan","image":"https://images.unsplash.com/photo-1508747703725-719777637510?auto=format&fit=crop&w=700&q=85","date":"04 Sep 2026","body":[
        "Bawang merah dan bawang putih bukan hanya penguat rasa, tapi juga menyimpan banyak nutrisi yang baik untuk tubuh.",
        "Bawang putih kaya akan senyawa allicin yang dipercaya membantu menjaga kesehatan jantung dan menurunkan tekanan darah. Mengonsumsinya secara rutin dalam masakan sehari-hari sudah memberi manfaatnya.",
        "Bawang merah mengandung quercetin, sejenis antioksidan yang membantu melawan radikal bebas. Kandungan seratnya juga baik untuk pencernaan.",
        "Tips dapur: simpan bawang di tempat kering dan berventilasi, jangan di kulkas agar tidak mudah berkecambah. Iris mendekati waktu memasak agar kandungan vitaminnya tidak banyak hilang."
    ]},
    {"id":5,"category":"Inspirasi resep","title":"7 Ide Masakan dari Telur dan Bawang","image":"https://images.unsplash.com/photo-1506976785307-8732e854ad03?auto=format&fit=crop&w=700&q=85","date":"01 Sep 2026","body":[
        "Telur dan bawang adalah dua bahan paling universal di dapur. Dari kombinasi sederhana ini lahir puluhan masakan lezat untuk kapan saja.",
        "Untuk sarapan, coba telur dadar gulung berbumbu bawang, telur ceplok sambal matah, atau orak-arik telur tomat. Semuanya siap dalam kurang dari sepuluh menit.",
        "Untuk makan malam, telur balado, telur kornet bawang, dan sup telur sederhana bisa jadi andalan saat isi kulkas tinggal sedikit.",
        "Inspirasi lain: telur kukus kecap, martabak telur mini, dan mie goreng telur. Simpan terus telur dan bawang di rumah, dan ide masakan tidak akan pernah kehabisan."
    ]},
    {"id":6,"category":"Kuliner Indonesia","title":"Kuliner Nusantara yang Wajib Dicoba","image":"https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=700&q=85","date":"29 Agu 2026","body":[
        "Setiap daerah di Indonesia punya hidangan khas yang mencerminkan budaya dan alam sekitarnya. Berikut kuliner Nusantara yang wajib masuk daftar wisata rasa kamu.",
        "Rendang dari Padang terkenal sebagai salah satu makanan terlezat di dunia, dimasak lama dengan santan dan rempah hingga bumbunya meresap sempurna.",
        "Lainnya ada gudeg Yogya yang manis gurih, coto Makassar yang hangat, rawon Surabaya dengan kuah hitam keluak, dan siwur Madura yang pedas menggigit.",
        "Jangan lewatkan pula soto Betawi, pempek Palembang, dan nasi liwet Sunda. Satu per satu, jelajahi Nusantara lewat piringnya."
    ]},
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password TEXT NOT NULL,
  avatar TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS recipes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  time INTEGER NOT NULL,
  difficulty TEXT NOT NULL,
  servings INTEGER NOT NULL,
  category TEXT NOT NULL,
  image TEXT NOT NULL,
  description TEXT NOT NULL,
  ingredients TEXT NOT NULL,
  steps TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS articles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  title TEXT NOT NULL,
  image TEXT NOT NULL,
  date TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""

DEFAULT_RECIPE_IMAGE = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=85"
DEFAULT_ARTICLE_IMAGE = "https://images.unsplash.com/photo-1466637574441-749b8f19452f?auto=format&fit=crop&w=700&q=85"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    db.commit()
    db.close()

def migrate_db():
    db = sqlite3.connect(DB_PATH)
    columns = [row[1] for row in db.execute("PRAGMA table_info(users)")]
    if "avatar" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN avatar TEXT")
        db.commit()
    db.close()

init_db()
migrate_db()

def save_avatar(upload, user_id):
    filename = (upload.filename or "").strip()
    if not filename or "." not in filename:
        return None, "Pilih file foto yang valid."
    extension = filename.rsplit(".", 1)[-1].lower()
    if extension not in AVATAR_EXTENSIONS:
        return None, "Format foto harus JPG, PNG, GIF, atau WEBP."
    os.makedirs(AVATAR_DIR, exist_ok=True)
    name = f"u{user_id}-{secrets.token_hex(8)}.{extension}"
    upload.save(os.path.join(AVATAR_DIR, name))
    return name, None

def delete_avatar(name):
    if not name:
        return
    path = os.path.join(AVATAR_DIR, os.path.basename(name))
    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass

def hash_password(password):
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120000)
    return f"{salt}${digest.hex()}"

def verify_password(password, stored):
    salt, _, digest = stored.partition("$")
    if not salt or not digest:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120000)
    return hmac.compare_digest(candidate.hex(), digest)

def get_current_user():
    if "user" in g:
        return g.user
    user = None
    user_id = session.get("user_id")
    if user_id:
        row = get_db().execute("SELECT id, name, email, avatar FROM users WHERE id = ?", (user_id,)).fetchone()
        user = dict(row) if row else None
        if user is None:
            session.pop("user_id", None)
    g.user = user
    return user

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if get_current_user() is None:
            flash("Silakan masuk terlebih dahulu untuk melanjutkan.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped

def owns(item):
    user = get_current_user()
    return bool(user and item.get("owner_id") == user["id"])

def safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("home")

def format_today():
    now = datetime.now()
    return f"{now.day:02d} {MONTHS_ID[now.month - 1]} {now.year}"

def split_lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]

def split_paragraphs(text):
    parts = re.split(r"\n\s*\n", (text or "").strip())
    return [re.sub(r"\s*\n\s*", " ", part).strip() for part in parts if part.strip()]

def recipe_from_row(row):
    return {
        "id": USER_ID_BASE + row["id"],
        "owner_id": row["user_id"],
        "owner_name": row["owner_name"],
        "owner_avatar": row["owner_avatar"],
        "name": row["name"],
        "time": row["time"],
        "difficulty": row["difficulty"],
        "servings": row["servings"],
        "category": row["category"],
        "image": row["image"],
        "desc": row["description"],
        "ingredients": json.loads(row["ingredients"]),
        "steps": json.loads(row["steps"]),
        "created_at": row["created_at"],
    }

def article_from_row(row):
    return {
        "id": USER_ID_BASE + row["id"],
        "owner_id": row["user_id"],
        "owner_name": row["owner_name"],
        "owner_avatar": row["owner_avatar"],
        "category": row["category"],
        "title": row["title"],
        "image": row["image"],
        "date": row["date"],
        "body": json.loads(row["body"]),
        "created_at": row["created_at"],
    }

RECIPE_QUERY = "SELECT r.*, u.name AS owner_name, u.avatar AS owner_avatar FROM recipes r JOIN users u ON u.id = r.user_id"
ARTICLE_QUERY = "SELECT a.*, u.name AS owner_name, u.avatar AS owner_avatar FROM articles a JOIN users u ON u.id = a.user_id"

def load_user_recipes(user_id=None):
    sql = RECIPE_QUERY
    params = ()
    if user_id is not None:
        sql += " WHERE r.user_id = ?"
        params = (user_id,)
    sql += " ORDER BY r.id DESC"
    return [recipe_from_row(row) for row in get_db().execute(sql, params).fetchall()]

def load_user_articles(user_id=None):
    sql = ARTICLE_QUERY
    params = ()
    if user_id is not None:
        sql += " WHERE a.user_id = ?"
        params = (user_id,)
    sql += " ORDER BY a.id DESC"
    return [article_from_row(row) for row in get_db().execute(sql, params).fetchall()]

def all_recipes():
    return load_user_recipes() + RECIPES

def all_articles():
    return load_user_articles() + ARTICLES

def find_recipe(recipe_id):
    if recipe_id >= USER_ID_BASE:
        rows = load_user_recipes()
        return next((r for r in rows if r["id"] == recipe_id), None)
    recipe = next((r for r in RECIPES if r["id"] == recipe_id), None)
    if recipe is None:
        return None
    recipe = dict(recipe)
    recipe.setdefault("owner_id", None)
    recipe.setdefault("owner_name", None)
    recipe.setdefault("owner_avatar", None)
    return recipe

def find_article(article_id):
    if article_id >= USER_ID_BASE:
        rows = load_user_articles()
        return next((a for a in rows if a["id"] == article_id), None)
    article = next((a for a in ARTICLES if a["id"] == article_id), None)
    if article is None:
        return None
    article = dict(article)
    article.setdefault("owner_id", None)
    article.setdefault("owner_name", None)
    article.setdefault("owner_avatar", None)
    return article

def get_favorites():
    return session.get("favorites", [])

@app.context_processor
def inject_globals():
    return {"favorite_ids": get_favorites(), "current_user": get_current_user(), "owns": owns}

@app.route("/")
def home():
    return render_template("home.html", recipes=all_recipes()[:3], ingredients=INGREDIENTS[:6])

@app.route("/bahan")
def bahan():
    q = request.args.get("q", "").strip().lower()
    items = [i for i in INGREDIENTS if q in i["name"].lower()] if q else INGREDIENTS
    recipes = all_recipes()
    counts = {i["name"]: sum(1 for r in recipes if uses_ingredient(r, i["name"])) for i in INGREDIENTS}
    return render_template("bahan.html", ingredients=items, query=request.args.get("q", ""), counts=counts)

@app.route("/resep")
def resep():
    q = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "Semua")
    selected = request.args.getlist("bahan")
    items = all_recipes()
    if q:
        pattern = re.compile(r'\b' + re.escape(q) + r'\b')
        items = [r for r in items if q in r["name"].lower() or q in r["desc"].lower() or pattern.search(" ".join(r["ingredients"]).lower())]
    if category != "Semua": items = [r for r in items if r["category"] == category]
    if selected:
        items = [r for r in items if any(uses_ingredient(r, s) for s in selected)]
    return render_template("resep.html", recipes=items, query=request.args.get("q",""), category=category, selected_bahan=selected)

@app.route("/resep/<int:recipe_id>")
def detail_resep(recipe_id):
    recipe = find_recipe(recipe_id)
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
    items = [a for a in all_articles() if q in (a["title"] + a["category"]).lower()] if q else all_articles()
    return render_template("artikel.html", articles=items, query=request.args.get("q",""))

@app.route("/artikel/<int:article_id>")
def detail_artikel(article_id):
    article = find_article(article_id)
    if not article: return redirect(url_for("artikel"))
    related = [a for a in all_articles() if a["id"] != article_id and a["category"] == article["category"]]
    if len(related) < 2:
        related += [a for a in all_articles() if a["id"] != article_id and a not in related]
    return render_template("detail_artikel.html", article=article, related=related[:3])

@app.route("/tentang")
def tentang():
    return render_template("tentang.html")

RECIPE_CATEGORIES = ["Indonesia", "Pedas"]
DIFFICULTIES = ["mudah", "sedang", "sulit"]
ARTICLE_CATEGORIES = ["Tips memasak", "Tips dapur", "Info bahan", "Kuliner Indonesia", "Inspirasi resep"]

def login_user(user):
    session["user_id"] = user["id"]
    g.user = user

def read_int_field(form, field, label, low, high, errors):
    try:
        number = int(form.get(field, "").strip())
    except ValueError:
        errors.append(f"{label} harus berupa angka.")
        return None
    if number < low or number > high:
        errors.append(f"{label} harus antara {low} dan {high}.")
        return None
    return number

def read_recipe_form(form):
    errors = []
    name = form.get("name", "").strip()
    if not name:
        errors.append("Nama resep wajib diisi.")
    elif len(name) > 90:
        errors.append("Nama resep maksimal 90 karakter.")
    time = read_int_field(form, "time", "Waktu memasak", 1, 999, errors)
    servings = read_int_field(form, "servings", "Jumlah porsi", 1, 50, errors)
    difficulty = form.get("difficulty", "mudah")
    if difficulty not in DIFFICULTIES:
        errors.append("Tingkat kesulitan tidak valid.")
        difficulty = "mudah"
    category = form.get("category", "Indonesia")
    if category not in RECIPE_CATEGORIES:
        errors.append("Kategori resep tidak valid.")
        category = "Indonesia"
    desc = form.get("desc", "").strip()
    if not desc:
        errors.append("Deskripsi resep wajib diisi.")
    ingredients = split_lines(form.get("ingredients"))
    if not ingredients:
        errors.append("Bahan resep minimal satu baris.")
    steps = split_lines(form.get("steps"))
    if not steps:
        errors.append("Langkah memasak minimal satu baris.")
    data = {
        "name": name,
        "time": time,
        "difficulty": difficulty,
        "servings": servings,
        "category": category,
        "image": form.get("image", "").strip() or DEFAULT_RECIPE_IMAGE,
        "desc": desc,
        "ingredients": ingredients,
        "steps": steps,
    }
    return data, errors

def read_article_form(form):
    errors = []
    title = form.get("title", "").strip()
    if not title:
        errors.append("Judul artikel wajib diisi.")
    elif len(title) > 120:
        errors.append("Judul artikel maksimal 120 karakter.")
    category = form.get("category", ARTICLE_CATEGORIES[0])
    if category not in ARTICLE_CATEGORIES:
        errors.append("Kategori artikel tidak valid.")
        category = ARTICLE_CATEGORIES[0]
    body = split_paragraphs(form.get("body"))
    if not body:
        errors.append("Isi artikel minimal satu paragraf.")
    data = {
        "title": title,
        "category": category,
        "image": form.get("image", "").strip() or DEFAULT_ARTICLE_IMAGE,
        "date": format_today(),
        "body": body,
    }
    return data, errors

@app.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("profil"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        errors = []
        if not name:
            errors.append("Nama wajib diisi.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors.append("Format email tidak valid.")
        if len(password) < 6:
            errors.append("Password minimal 6 karakter.")
        if password != confirm:
            errors.append("Konfirmasi password tidak cocok.")
        if not errors:
            db = get_db()
            if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                errors.append("Email sudah terdaftar. Silakan masuk atau gunakan email lain.")
            else:
                cursor = db.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", (name, email, hash_password(password)))
                db.commit()
                login_user({"id": cursor.lastrowid, "name": name, "email": email, "avatar": None})
                flash(f"Akun berhasil dibuat. Selamat datang, {name}!", "success")
                return redirect(safe_next(request.args.get("next")))
        for error in errors:
            flash(error, "error")
    return render_template("register.html", next=request.args.get("next", ""))

@app.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("profil"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        row = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row and verify_password(password, row["password"]):
            login_user({"id": row["id"], "name": row["name"], "email": row["email"], "avatar": row["avatar"]})
            flash(f"Selamat datang kembali, {row['name']}!", "success")
            return redirect(safe_next(request.args.get("next")))
        flash("Email atau password salah.", "error")
    return render_template("login.html", next=request.args.get("next", ""))

@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    g.user = None
    flash("Anda telah keluar dari akun.", "success")
    return redirect(url_for("home"))

@app.errorhandler(413)
def upload_too_large(error):
    flash("Ukuran foto terlalu besar. Maksimal 4 MB.", "error")
    return redirect(url_for("profil"))

@app.route("/profil", methods=["GET", "POST"])
@login_required
def profil():
    user = get_current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        errors = []
        if not name:
            errors.append("Nama wajib diisi.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors.append("Format email tidak valid.")
        if password and len(password) < 6:
            errors.append("Password baru minimal 6 karakter.")
        if password and password != confirm:
            errors.append("Konfirmasi password tidak cocok.")
        new_avatar = user.get("avatar")
        upload = request.files.get("avatar")
        if upload and upload.filename:
            new_avatar, avatar_error = save_avatar(upload, user["id"])
            if avatar_error:
                errors.append(avatar_error)
        elif request.form.get("remove_avatar") == "on":
            new_avatar = None
        if not errors:
            db = get_db()
            taken = db.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user["id"])).fetchone()
            if taken:
                errors.append("Email sudah dipakai akun lain.")
            else:
                if password:
                    db.execute("UPDATE users SET name = ?, email = ?, avatar = ?, password = ? WHERE id = ?",
                               (name, email, new_avatar, hash_password(password), user["id"]))
                else:
                    db.execute("UPDATE users SET name = ?, email = ?, avatar = ? WHERE id = ?",
                               (name, email, new_avatar, user["id"]))
                db.commit()
                if user.get("avatar") and user["avatar"] != new_avatar:
                    delete_avatar(user["avatar"])
                login_user({"id": user["id"], "name": name, "email": email, "avatar": new_avatar})
                flash("Profil berhasil diperbarui.", "success")
                return redirect(url_for("profil"))
        if new_avatar and new_avatar != user.get("avatar"):
            delete_avatar(new_avatar)
        for error in errors:
            flash(error, "error")
    return render_template(
        "profil.html",
        user=user,
        my_recipes=load_user_recipes(user["id"]),
        my_articles=load_user_articles(user["id"]),
        favorite_recipes=[r for r in all_recipes() if r["id"] in get_favorites()],
    )

@app.route("/resep/baru", methods=["GET", "POST"])
@login_required
def add_recipe():
    user = get_current_user()
    values, ing_text, step_text = {}, "", ""
    if request.method == "POST":
        values, ing_text, step_text = request.form, request.form.get("ingredients", ""), request.form.get("steps", "")
        data, errors = read_recipe_form(request.form)
        if not errors:
            db = get_db()
            cursor = db.execute(
                "INSERT INTO recipes (user_id, name, time, difficulty, servings, category, image, description, ingredients, steps)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], data["name"], data["time"], data["difficulty"], data["servings"], data["category"],
                 data["image"], data["desc"], json.dumps(data["ingredients"], ensure_ascii=False),
                 json.dumps(data["steps"], ensure_ascii=False)),
            )
            db.commit()
            flash("Resep berhasil dibagikan ke katalog.", "success")
            return redirect(url_for("detail_resep", recipe_id=USER_ID_BASE + cursor.lastrowid))
        for error in errors:
            flash(error, "error")
    return render_template("resep_form.html", recipe=None, values=values, ing_text=ing_text, step_text=step_text)

@app.route("/resep/<int:recipe_id>/edit", methods=["GET", "POST"])
@login_required
def edit_recipe(recipe_id):
    recipe = find_recipe(recipe_id)
    if not recipe:
        flash("Resep tidak ditemukan.", "error")
        return redirect(url_for("resep"))
    if not owns(recipe):
        flash("Anda tidak punya akses untuk mengubah resep ini.", "error")
        return redirect(url_for("detail_resep", recipe_id=recipe_id))
    if request.method == "POST":
        values, ing_text, step_text = request.form, request.form.get("ingredients", ""), request.form.get("steps", "")
        data, errors = read_recipe_form(request.form)
        if not errors:
            db = get_db()
            db.execute(
                "UPDATE recipes SET name = ?, time = ?, difficulty = ?, servings = ?, category = ?, image = ?,"
                " description = ?, ingredients = ?, steps = ? WHERE id = ? AND user_id = ?",
                (data["name"], data["time"], data["difficulty"], data["servings"], data["category"], data["image"],
                 data["desc"], json.dumps(data["ingredients"], ensure_ascii=False),
                 json.dumps(data["steps"], ensure_ascii=False), recipe_id - USER_ID_BASE, get_current_user()["id"]),
            )
            db.commit()
            flash("Resep berhasil diperbarui.", "success")
            return redirect(url_for("detail_resep", recipe_id=recipe_id))
        for error in errors:
            flash(error, "error")
    else:
        values = recipe
        ing_text = "\n".join(recipe["ingredients"])
        step_text = "\n".join(recipe["steps"])
    return render_template("resep_form.html", recipe=recipe, values=values, ing_text=ing_text, step_text=step_text)

@app.route("/resep/<int:recipe_id>/hapus", methods=["POST"])
@login_required
def delete_recipe(recipe_id):
    recipe = find_recipe(recipe_id)
    if not recipe:
        flash("Resep tidak ditemukan.", "error")
        return redirect(url_for("resep"))
    if not owns(recipe):
        flash("Anda tidak punya akses untuk menghapus resep ini.", "error")
        return redirect(url_for("detail_resep", recipe_id=recipe_id))
    db = get_db()
    db.execute("DELETE FROM recipes WHERE id = ? AND user_id = ?", (recipe_id - USER_ID_BASE, get_current_user()["id"]))
    db.commit()
    if recipe_id in get_favorites():
        session["favorites"] = [f for f in get_favorites() if f != recipe_id]
    flash("Resep berhasil dihapus.", "success")
    return redirect(url_for("profil"))

@app.route("/artikel/baru", methods=["GET", "POST"])
@login_required
def add_article():
    user = get_current_user()
    values, body_text = {}, ""
    if request.method == "POST":
        values, body_text = request.form, request.form.get("body", "")
        data, errors = read_article_form(request.form)
        if not errors:
            db = get_db()
            cursor = db.execute(
                "INSERT INTO articles (user_id, category, title, image, date, body) VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], data["category"], data["title"], data["image"], data["date"],
                 json.dumps(data["body"], ensure_ascii=False)),
            )
            db.commit()
            flash("Artikel berhasil dibagikan.", "success")
            return redirect(url_for("detail_artikel", article_id=USER_ID_BASE + cursor.lastrowid))
        for error in errors:
            flash(error, "error")
    return render_template("artikel_form.html", article=None, values=values, body_text=body_text)

@app.route("/artikel/<int:article_id>/edit", methods=["GET", "POST"])
@login_required
def edit_article(article_id):
    article = find_article(article_id)
    if not article:
        flash("Artikel tidak ditemukan.", "error")
        return redirect(url_for("artikel"))
    if not owns(article):
        flash("Anda tidak punya akses untuk mengubah artikel ini.", "error")
        return redirect(url_for("detail_artikel", article_id=article_id))
    if request.method == "POST":
        values, body_text = request.form, request.form.get("body", "")
        data, errors = read_article_form(request.form)
        if not errors:
            db = get_db()
            db.execute(
                "UPDATE articles SET category = ?, title = ?, image = ?, date = ?, body = ? WHERE id = ? AND user_id = ?",
                (data["category"], data["title"], data["image"], data["date"],
                 json.dumps(data["body"], ensure_ascii=False), article_id - USER_ID_BASE, get_current_user()["id"]),
            )
            db.commit()
            flash("Artikel berhasil diperbarui.", "success")
            return redirect(url_for("detail_artikel", article_id=article_id))
        for error in errors:
            flash(error, "error")
    else:
        values = article
        body_text = "\n\n".join(article["body"])
    return render_template("artikel_form.html", article=article, values=values, body_text=body_text)

@app.route("/artikel/<int:article_id>/hapus", methods=["POST"])
@login_required
def delete_article(article_id):
    article = find_article(article_id)
    if not article:
        flash("Artikel tidak ditemukan.", "error")
        return redirect(url_for("artikel"))
    if not owns(article):
        flash("Anda tidak punya akses untuk menghapus artikel ini.", "error")
        return redirect(url_for("detail_artikel", article_id=article_id))
    db = get_db()
    db.execute("DELETE FROM articles WHERE id = ? AND user_id = ?", (article_id - USER_ID_BASE, get_current_user()["id"]))
    db.commit()
    flash("Artikel berhasil dihapus.", "success")
    return redirect(url_for("profil"))

if __name__ == "__main__":
    app.run(debug=True)
