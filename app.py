
from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
import os
import random

# ================= تنظیمات اصلی =================

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///music.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024

db = SQLAlchemy(app)

# اطلاعات ورود ادمین از تنظیمات Render خوانده می‌شود
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# مسیر پوشه‌های آپلود
STATIC_FOLDER = os.path.join(app.root_path, "static")

AUDIO_FOLDER = os.path.join(STATIC_FOLDER, "audio")
COVER_FOLDER = os.path.join(STATIC_FOLDER, "covers")
VIDEO_FOLDER = os.path.join(STATIC_FOLDER, "videos")
ADS_FOLDER = os.path.join(STATIC_FOLDER, "ads")

# ساخت خودکار پوشه‌ها
for folder in [AUDIO_FOLDER, COVER_FOLDER, VIDEO_FOLDER, ADS_FOLDER]:
    os.makedirs(folder, exist_ok=True)


# ================= مدل‌های دیتابیس =================

class Track(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    artist = db.Column(db.String(200), nullable=False)
    genre = db.Column(db.String(100))
    audio_file = db.Column(db.String(300))
    cover_file = db.Column(db.String(300))
    video_file = db.Column(db.String(300))
    lyrics = db.Column(db.Text)


class Ad(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.String(200))
    image_file = db.Column(db.String(300))
    link = db.Column(db.String(500))
    video_file = db.Column(db.String(300))


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    email = db.Column(db.String(200), unique=True)
    password = db.Column(db.String(200))


# ================= صفحه اصلی =================

@app.route("/")
def index():
    query = request.args.get("q", "").strip()

    if query:
        tracks = Track.query.filter(
            (Track.title.contains(query)) |
            (Track.artist.contains(query))
        ).all()
    else:
        tracks = Track.query.all()

    ads = Ad.query.all()
    random_ad = random.choice(ads) if ads else None

    genres_raw = db.session.query(Track.genre).distinct().all()
    genres = [g[0] for g in genres_raw if g[0]]

    return render_template(
        "index.html",
        tracks=tracks,
        ad=random_ad,
        genres=genres,
        query=query
    )


# ================= صفحه اختصاصی آهنگ =================

@app.route("/track/<int:id>")
def track_detail(id):
    track = Track.query.get_or_404(id)

    ads = Ad.query.all()
    random_ad = random.choice(ads) if ads else None

    related_tracks = Track.query.filter(
        Track.genre == track.genre,
        Track.id != track.id
    ).limit(5).all()

    return render_template(
        "track.html",
        track=track,
        ad=random_ad,
        related_tracks=related_tracks
    )


# ================= پنل ادمین =================

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")

        if (
            ADMIN_PASSWORD
            and email == ADMIN_EMAIL
            and password == ADMIN_PASSWORD
        ):
            session["admin"] = True
            return redirect(url_for("admin"))

        return "ورود ناموفق. ایمیل یا رمز اشتباه است."

    if not session.get("admin"):
        return render_template("admin.html", logged_in=False)

    tracks = Track.query.all()
    ads = Ad.query.all()

    return render_template(
        "admin.html",
        logged_in=True,
        tracks=tracks,
        ads=ads
    )


# ================= افزودن آهنگ =================

@app.route("/admin/add_track", methods=["POST"])
def add_track():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    title = request.form.get("title", "").strip()
    artist = request.form.get("artist", "").strip()
    genre = request.form.get("genre", "").strip()
    lyrics = request.form.get("lyrics", "").strip()

    audio = request.files.get("audio")
    cover = request.files.get("cover")
    video = request.files.get("video")

    if not title or not artist or not audio or not audio.filename:
        return "اطلاعات ناقص است."

    audio_filename = secure_filename(audio.filename)

    if not audio_filename:
        return "نام فایل صوتی نامعتبر است."

    audio.save(os.path.join(AUDIO_FOLDER, audio_filename))

    cover_filename = ""

    if cover and cover.filename:
        cover_filename = secure_filename(cover.filename)

        if cover_filename:
            cover.save(os.path.join(COVER_FOLDER, cover_filename))

    video_filename = ""

    if video and video.filename:
        video_filename = secure_filename(video.filename)

        if video_filename:
            video.save(os.path.join(VIDEO_FOLDER, video_filename))

    new_track = Track(
        title=title,
        artist=artist,
        genre=genre,
        audio_file=audio_filename,
        cover_file=cover_filename,
        video_file=video_filename,
        lyrics=lyrics
    )

    db.session.add(new_track)
    db.session.commit()

    return redirect(url_for("admin"))


# ================= حذف آهنگ =================

@app.route("/admin/delete_track/<int:id>")
def delete_track(id):
    if not session.get("admin"):
        return redirect(url_for("admin"))

    track = Track.query.get_or_404(id)

    if track.audio_file:
        path = os.path.join(AUDIO_FOLDER, track.audio_file)
        if os.path.exists(path):
            os.remove(path)

    if track.cover_file:
        path = os.path.join(COVER_FOLDER, track.cover_file)
        if os.path.exists(path):
            os.remove(path)

    if track.video_file:
        path = os.path.join(VIDEO_FOLDER, track.video_file)
        if os.path.exists(path):
            os.remove(path)

    db.session.delete(track)
    db.session.commit()

    return redirect(url_for("admin"))


# ================= افزودن تبلیغ =================

@app.route("/admin/add_ad", methods=["POST"])
def add_ad():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    text = request.form.get("text", "").strip()
    link = request.form.get("link", "").strip()

    image = request.files.get("image")
    video = request.files.get("video")

    if not text or not link:
        return "متن و لینک تبلیغ الزامی است."

    image_filename = ""

    if image and image.filename:
        image_filename = secure_filename(image.filename)

        if image_filename:
            image.save(os.path.join(ADS_FOLDER, image_filename))

    video_filename = ""

    if video and video.filename:
        video_filename = secure_filename(video.filename)

        if video_filename:
            video.save(os.path.join(ADS_FOLDER, video_filename))

    new_ad = Ad(
        text=text,
        link=link,
        image_file=image_filename,
        video_file=video_filename
    )

    db.session.add(new_ad)
    db.session.commit()

    return redirect(url_for("admin"))


# ================= حذف تبلیغ =================

@app.route("/admin/delete_ad/<int:id>")
def delete_ad(id):
    if not session.get("admin"):
        return redirect(url_for("admin"))

    ad = Ad.query.get_or_404(id)

    if ad.image_file:
        path = os.path.join(ADS_FOLDER, ad.image_file)
        if os.path.exists(path):
            os.remove(path)

    if ad.video_file:
        path = os.path.join(ADS_FOLDER, ad.video_file)
        if os.path.exists(path):
            os.remove(path)

    db.session.delete(ad)
    db.session.commit()

    return redirect(url_for("admin"))


# ================= ثبت‌نام =================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not first_name or not last_name or not email or not password:
            return "همه فیلدها الزامی هستند."

        if User.query.filter_by(email=email).first():
            return "این ایمیل قبلاً ثبت شده است."

        new_user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        return "ثبت‌نام موفق!"

    return render_template("register.html")


# ================= خروج ادمین =================

@app.route("/admin/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("index"))


# ================= ساخت دیتابیس =================
# این قسمت هنگام اجرای Gunicorn در Render هم اجرا می‌شود.

with app.app_context():
    db.create_all()


# ================= اجرای محلی =================

if __name__ == "__main__":
    app.run(debug=False)
