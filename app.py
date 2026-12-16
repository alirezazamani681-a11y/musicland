from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
import os
import random

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///music.db'
app.config['UPLOAD_FOLDER'] = 'static'
db = SQLAlchemy(app)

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
@app.route('/')
def index():
    query = request.args.get('q', '').strip()
    if query:
        tracks = Track.query.filter(
            (Track.title.contains(query)) | (Track.artist.contains(query))
        ).all()
    else:
        tracks = Track.query.all()

    ads = Ad.query.all()
    random_ad = random.choice(ads) if ads else None
    genres_raw = db.session.query(Track.genre).distinct().all()
    genres = [g[0] for g in genres_raw if g[0]]

    return render_template('index.html', tracks=tracks, ad=random_ad, genres=genres, query=query)

# ================= صفحه اختصاصی آهنگ =================
@app.route('/track/<int:id>')
def track_detail(id):
    track = Track.query.get_or_404(id)
    ads = Ad.query.all()
    random_ad = random.choice(ads) if ads else None
    related_tracks = Track.query.filter(
        Track.genre == track.genre, 
        Track.id != track.id
    ).limit(5).all()
    return render_template('track.html', track=track, ad=random_ad, related_tracks=related_tracks)

# ================= پنل ادمین =================
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        email = request.form.get('email', '')
        password = request.form.get('password', '')
        if email == 'amirali@gmail.com' and password == '46550043':
            session['admin'] = True
            return redirect(url_for('admin'))
        return 'ورود ناموفق. ایمیل یا رمز اشتباه است.'

    if not session.get('admin'):
        return render_template('admin.html', logged_in=False)
    
    tracks = Track.query.all()
    ads = Ad.query.all()
    return render_template('admin.html', logged_in=True, tracks=tracks, ads=ads)

# ================= افزودن آهنگ =================
@app.route('/admin/add_track', methods=['POST'])
def add_track():
    if not session.get('admin'):
        return redirect(url_for('admin'))

    title = request.form.get('title', '').strip()
    artist = request.form.get('artist', '').strip()
    genre = request.form.get('genre', '').strip()
    lyrics = request.form.get('lyrics', '').strip()
    
    audio = request.files.get('audio')
    cover = request.files.get('cover')
    video = request.files.get('video')

    if not title or not artist or not audio or audio.filename == '':
        return 'اطلاعات ناقص است.'

    # ذخیره صدا
    audio_filename = secure_filename(audio.filename)
    audio.save(os.path.join('static/audio', audio_filename))

    # ذخیره کاور
    cover_filename = ''
    if cover and cover.filename:
        cover_filename = secure_filename(cover.filename)
        cover.save(os.path.join('static/covers', cover_filename))

    # ذخیره ویدیو
    video_filename = ''
    if video and video.filename:
        video_filename = secure_filename(video.filename)
        video.save(os.path.join('static/videos', video_filename))

    new_track = Track(title=title, artist=artist, genre=genre, audio_file=audio_filename, cover_file=cover_filename, video_file=video_filename, lyrics=lyrics)
    db.session.add(new_track)
    db.session.commit()
    return redirect(url_for('admin'))

# ================= حذف آهنگ =================
@app.route('/admin/delete_track/<int:id>')
def delete_track(id):
    if not session.get('admin'):
        return redirect(url_for('admin'))
    track = Track.query.get_or_404(id)
    
    if track.audio_file:
        audio_path = os.path.join('static/audio', track.audio_file)
        if os.path.exists(audio_path): os.remove(audio_path)
    if track.cover_file:
        cover_path = os.path.join('static/covers', track.cover_file)
        if os.path.exists(cover_path): os.remove(cover_path)
    if track.video_file:
        video_path = os.path.join('static/videos', track.video_file)
        if os.path.exists(video_path): os.remove(video_path)

    db.session.delete(track)
    db.session.commit()
    return redirect(url_for('admin'))

# ================= افزودن تبلیغ =================
@app.route('/admin/add_ad', methods=['POST'])
def add_ad():
    if not session.get('admin'):
        return redirect(url_for('admin'))
    text = request.form.get('text', '').strip()
    link = request.form.get('link', '').strip()
    image = request.files.get('image')
    video = request.files.get('video')

    if not text or not link:
        return 'متن و لینک تبلیغ الزامی است.'

    image_filename = ''
    if image and image.filename:
        image_filename = secure_filename(image.filename)
        image.save(os.path.join('static/ads', image_filename))

    video_filename = ''
    if video and video.filename:
        video_filename = secure_filename(video.filename)
        video.save(os.path.join('static/ads', video_filename))

    new_ad = Ad(text=text, link=link, image_file=image_filename, video_file=video_filename)
    db.session.add(new_ad)
    db.session.commit()
    return redirect(url_for('admin'))

# ================= حذف تبلیغ =================
@app.route('/admin/delete_ad/<int:id>')
def delete_ad(id):
    if not session.get('admin'):
        return redirect(url_for('admin'))
    ad = Ad.query.get_or_404(id)
    if ad.image_file:
        image_path = os.path.join('static/ads', ad.image_file)
        if os.path.exists(image_path): os.remove(image_path)
    if ad.video_file:
        video_path = os.path.join('static/ads', ad.video_file)
        if os.path.exists(video_path): os.remove(video_path)
    db.session.delete(ad)
    db.session.commit()
    return redirect(url_for('admin'))

# ================= ثبت‌نام =================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not first_name or not last_name or not email or not password:
            return 'همه فیلدها الزامی هستند.'

        if User.query.filter_by(email=email).first():
            return 'این ایمیل قبلاً ثبت شده است.'

        new_user = User(first_name=first_name, last_name=last_name, email=email, password=password)
        db.session.add(new_user)
        db.session.commit()
        return 'ثبت‌نام موفق!'

    return render_template('register.html')

# ================= خروج ادمین =================
@app.route('/admin/logout')
def logout():
    session.pop('admin', None)
    return redirect(url_for('index'))

# ================= اجرای برنامه =================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)