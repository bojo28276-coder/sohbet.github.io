# app.py
import os
import random
from datetime import datetime
from flask import Flask, render_template, request, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_sqlalchemy import SQLAlchemy

# Uygulama ve veritabanı ayarları
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here_change_in_production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chat.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*")


# Kullanıcı modeli
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    is_premium = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<User {self.username}>'


# Mesaj modeli
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    room = db.Column(db.String(50), default='genel')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_premium_message = db.Column(db.Boolean, default=True)

    user = db.relationship('User', backref=db.backref('messages', lazy=True))

    def __repr__(self):
        return f'<Message {self.content[:20]}>'


# Premium özellikler sınıfı
class PremiumFeatures:
    @staticmethod
    def get_all_features():
        return [
            "Özel emojiler kullanma",
            "Sınırsız mesaj gönderme",
            "Özel profil resimleri",
            "Gelişmiş profil özelleştirme",
            "Özel temalar",
            "Gizli sohbet odaları",
            "Mesaj şifreleme",
            "Özel bildirim sesleri",
            "Gelişmiş arama özellikleri",
            "Mesaj zamanlayıcı",
            "Otomatik çeviri",
            "Medya paylaşımı (resim, video)",
            "Dosya paylaşımı",
            "Sesli mesaj gönderme",
            "Görüntülü arama",
            "Ekran paylaşımı",
            "Özel yazı tipleri",
            "Mesaj efektleri",
            "Geçici mesajlar",
            "Mesajı geri çekme",
            "Çevrimdışı mesajlaşma",
            "Gruplar oluşturma",
            "Gruplara özel davetler",
            "Özel etkinlikler oluşturma",
            "Anket oluşturma",
            "Konum paylaşımı",
            "Özel kişisel durum mesajları",
            "Gelişmiş gizlilik ayarları",
            "İki faktörlü kimlik doğrulama",
            "Özel müzik entegrasyonu"
        ]


# Veritabanını oluştur
with app.app_context():
    db.create_all()


# Ana sayfa
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('chat'))
    return render_template('index.html')


# Giriş işlemi
@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']

    # Kullanıcıyı bul veya oluştur
    user = User.query.filter_by(username=username).first()
    if not user:
        user = User(username=username, is_premium=True)  # Herkes premium
        db.session.add(user)
        db.session.commit()

    # Oturumu başlat
    session['user_id'] = user.id
    session['username'] = user.username
    session['is_premium'] = user.is_premium

    return redirect(url_for('chat'))


# Sohbet sayfası
@app.route('/chat')
def chat():
    if 'user_id' not in session:
        return redirect(url_for('index'))

    # Son mesajları al
    messages = Message.query.order_by(Message.timestamp.asc()).all()
    features = PremiumFeatures.get_all_features()

    return render_template('chat.html',
                           username=session['username'],
                           is_premium=session['is_premium'],
                           messages=messages,
                           features=features)


# Çıkış işlemi
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# SocketIO olayları
@socketio.on('connect')
def handle_connect():
    if 'user_id' in session:
        join_room('genel')
        emit('user_joined', {
            'username': session['username'],
            'message': f"{session['username']} sohbete katıldı",
            'timestamp': datetime.utcnow().strftime('%H:%M:%S')
        }, room='genel')


@socketio.on('disconnect')
def handle_disconnect():
    if 'user_id' in session:
        leave_room('genel')
        emit('user_left', {
            'username': session['username'],
            'message': f"{session['username']} sohbetten ayrıldı",
            'timestamp': datetime.utcnow().strftime('%H:%M:%S')
        }, room='genel')


@socketio.on('send_message')
def handle_send_message(data):
    if 'user_id' not in session:
        return

    user_id = session['user_id']
    content = data['message']

    # Mesajı kaydet
    message = Message(
        content=content,
        user_id=user_id,
        room='genel',
        is_premium_message=session['is_premium']
    )
    db.session.add(message)
    db.session.commit()

    # Mesajı tüm kullanıcılara gönder
    emit('new_message', {
        'id': message.id,
        'content': message.content,
        'username': session['username'],
        'timestamp': message.timestamp.strftime('%H:%M:%S'),
        'is_premium': session['is_premium']
    }, room='genel')


# Şablonlar için HTML içerikleri
@app.route('/templates/<template_name>')
def serve_template(template_name):
    if template_name == 'index.html':
        return '''
        <!DOCTYPE html>
        <html lang="tr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Premium Sohbet</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    margin: 0;
                    padding: 0;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                }
                .login-container {
                    background: white;
                    padding: 2rem;
                    border-radius: 10px;
                    box-shadow: 0 10px 25px rgba(0,0,0,0.2);
                    width: 90%;
                    max-width: 400px;
                }
                h1 {
                    text-align: center;
                    color: #333;
                    margin-bottom: 1.5rem;
                }
                input[type="text"] {
                    width: 100%;
                    padding: 12px;
                    margin-bottom: 1rem;
                    border: 1px solid #ddd;
                    border-radius: 5px;
                    font-size: 16px;
                    box-sizing: border-box;
                }
                button {
                    width: 100%;
                    padding: 12px;
                    background: #667eea;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    font-size: 16px;
                    cursor: pointer;
                    transition: background 0.3s;
                }
                button:hover {
                    background: #5a6fd5;
                }
                .premium-badge {
                    background: gold;
                    color: #333;
                    padding: 5px 10px;
                    border-radius: 20px;
                    font-weight: bold;
                    margin-left: 10px;
                    font-size: 12px;
                }
            </style>
        </head>
        <body>
            <div class="login-container">
                <h1>Premium Sohbet <span class="premium-badge">HERKES PREMIUM</span></h1>
                <form action="/login" method="post">
                    <input type="text" name="username" placeholder="Kullanıcı adınız" required>
                    <button type="submit">Sohbete Katıl</button>
                </form>
            </div>
        </body>
        </html>
        '''

    elif template_name == 'chat.html':
        return '''
        <!DOCTYPE html>
        <html lang="tr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Sohbet Odası</title>
            <style>
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                body {
                    font-family: Arial, sans-serif;
                    background: #f0f2f5;
                    height: 100vh;
                    display: flex;
                    flex-direction: column;
                }
                .header {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 1rem;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                }
                .header h1 {
                    font-size: 1.5rem;
                }
                .user-info {
                    display: flex;
                    align-items: center;
                }
                .premium-badge {
                    background: gold;
                    color: #333;
                    padding: 3px 8px;
                    border-radius: 20px;
                    font-weight: bold;
                    margin-left: 10px;
                    font-size: 12px;
                }
                .logout-btn {
                    background: rgba(255,255,255,0.2);
                    border: none;
                    color: white;
                    padding: 5px 10px;
                    border-radius: 5px;
                    cursor: pointer;
                    margin-left: 10px;
                }
                .container {
                    display: flex;
                    flex: 1;
                    overflow: hidden;
                }
                .sidebar {
                    width: 250px;
                    background: white;
                    padding: 1rem;
                    overflow-y: auto;
                    display: none;
                }
                .chat-area {
                    flex: 1;
                    display: flex;
                    flex-direction: column;
                }
                .messages {
                    flex: 1;
                    padding: 1rem;
                    overflow-y: auto;
                    background: white;
                }
                .message {
                    margin-bottom: 1rem;
                    padding: 0.5rem;
                    border-radius: 10px;
                    max-width: 80%;
                }
                .message.self {
                    background: #e3f2fd;
                    margin-left: auto;
                }
                .message.other {
                    background: #f1f0f0;
                }
                .message-header {
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 5px;
                    font-size: 0.9rem;
                }
                .username {
                    font-weight: bold;
                }
                .premium-username {
                    color: #ff9900;
                }
                .timestamp {
                    color: #777;
                    font-size: 0.8rem;
                }
                .input-area {
                    display: flex;
                    padding: 1rem;
                    background: white;
                    border-top: 1px solid #ddd;
                }
                .message-input {
                    flex: 1;
                    padding: 10px;
                    border: 1px solid #ddd;
                    border-radius: 20px;
                    margin-right: 10px;
                }
                .send-btn {
                    background: #667eea;
                    color: white;
                    border: none;
                    border-radius: 20px;
                    padding: 10px 20px;
                    cursor: pointer;
                }
                .features-btn {
                    position: fixed;
                    bottom: 20px;
                    right: 20px;
                    background: #667eea;
                    color: white;
                    border: none;
                    border-radius: 50%;
                    width: 50px;
                    height: 50px;
                    font-size: 1.5rem;
                    cursor: pointer;
                    box-shadow: 0 3px 10px rgba(0,0,0,0.2);
                }
                .features-modal {
                    display: none;
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: rgba(0,0,0,0.5);
                    justify-content: center;
                    align-items: center;
                    z-index: 1000;
                }
                .features-content {
                    background: white;
                    padding: 2rem;
                    border-radius: 10px;
                    width: 90%;
                    max-width: 500px;
                    max-height: 80vh;
                    overflow-y: auto;
                }
                .features-list {
                    list-style-type: none;
                }
                .features-list li {
                    padding: 0.5rem 0;
                    border-bottom: 1px solid #eee;
                }
                .close-btn {
                    float: right;
                    cursor: pointer;
                    font-size: 1.5rem;
                }
                @media (max-width: 768px) {
                    .sidebar {
                        display: none;
                    }
                    .container {
                        flex-direction: column;
                    }
                }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Premium Sohbet</h1>
                <div class="user-info">
                    <span class="username">''' + session.get('username', 'Misafir') + '''</span>
                    <span class="premium-badge">PREMIUM</span>
                    <button class="logout-btn" onclick="location.href='/logout'">Çıkış</button>
                </div>
            </div>

            <div class="container">
                <div class="sidebar">
                    <h2>Çevrimiçi Kullanıcılar</h2>
                    <div id="online-users"></div>
                </div>

                <div class="chat-area">
                    <div class="messages" id="messages">
                        <!-- Mesajlar buraya dinamik olarak eklenecek -->
                    </div>

                    <div class="input-area">
                        <input type="text" class="message-input" id="message-input" placeholder="Mesajınızı yazın...">
                        <button class="send-btn" id="send-btn">Gönder</button>
                    </div>
                </div>
            </div>

            <button class="features-btn" id="features-btn">★</button>

            <div class="features-modal" id="features-modal">
                <div class="features-content">
                    <span class="close-btn" id="close-features">&times;</span>
                    <h2>Premium Özellikler</h2>
                    <ul class="features-list">
                        {% for feature in features %}
                        <li>{{ feature }}</li>
                        {% endfor %}
                    </ul>
                </div>
            </div>

            <script src="https://cdn.socket.io/4.5.0/socket.io.min.js"></script>
            <script>
                const socket = io();
                const messagesContainer = document.getElementById('messages');
                const messageInput = document.getElementById('message-input');
                const sendBtn = document.getElementById('send-btn');
                const featuresBtn = document.getElementById('features-btn');
                const featuresModal = document.getElementById('features-modal');
                const closeFeatures = document.getElementById('close-features');

                // Önceki mesajları yükle
                const messages = {{ messages | tojson }};
                messages.forEach(msg => {
                    addMessageToChat(msg);
                });

                // Mesaj gönderme
                function sendMessage() {
                    const message = messageInput.value.trim();
                    if (message) {
                        socket.emit('send_message', { message: message });
                        messageInput.value = '';
                    }
                }

                sendBtn.addEventListener('click', sendMessage);
                messageInput.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter') {
                        sendMessage();
                    }
                });

                // Yeni mesaj alma
                socket.on('new_message', (data) => {
                    addMessageToChat(data);
                    messagesContainer.scrollTop = messagesContainer.scrollHeight;
                });

                // Kullanıcı katıldı/ayrıldı bildirimleri
                socket.on('user_joined', (data) => {
                    addSystemMessage(data.message, data.timestamp);
                });

                socket.on('user_left', (data) => {
                    addSystemMessage(data.message, data.timestamp);
                });

                // Mesajı chat alanına ekle
                function addMessageToChat(data) {
                    const messageDiv = document.createElement('div');
                    messageDiv.className = `message ${data.username === '{{ session.username }}' ? 'self' : 'other'}`;

                    const messageHeader = document.createElement('div');
                    messageHeader.className = 'message-header';

                    const usernameSpan = document.createElement('span');
                    usernameSpan.className = data.is_premium ? 'username premium-username' : 'username';
                    usernameSpan.textContent = data.username;

                    const timestampSpan = document.createElement('span');
                    timestampSpan.className = 'timestamp';
                    timestampSpan.textContent = data.timestamp;

                    messageHeader.appendChild(usernameSpan);
                    messageHeader.appendChild(timestampSpan);

                    const contentDiv = document.createElement('div');
                    contentDiv.textContent = data.content;

                    messageDiv.appendChild(messageHeader);
                    messageDiv.appendChild(contentDiv);

                    messagesContainer.appendChild(messageDiv);
                    messagesContainer.scrollTop = messagesContainer.scrollHeight;
                }

                // Sistem mesajı ekle
                function addSystemMessage(message, timestamp) {
                    const systemDiv = document.createElement('div');
                    systemDiv.style.textAlign = 'center';
                    systemDiv.style.margin = '10px 0';
                    systemDiv.style.color = '#777';
                    systemDiv.style.fontSize = '0.9rem';
                    systemDiv.textContent = `${message} (${timestamp})`;
                    messagesContainer.appendChild(systemDiv);
                    messagesContainer.scrollTop = messagesContainer.scrollHeight;
                }

                // Premium özellikler modal'ını aç/kapa
                featuresBtn.addEventListener('click', () => {
                    featuresModal.style.display = 'flex';
                });

                closeFeatures.addEventListener('click', () => {
                    featuresModal.style.display = 'none';
                });

                featuresModal.addEventListener('click', (e) => {
                    if (e.target === featuresModal) {
                        featuresModal.style.display = 'none';
                    }
                });

                // Sayfa yüklendiğinde en alta kaydır
                window.addEventListener('load', () => {
                    messagesContainer.scrollTop = messagesContainer.scrollHeight;
                });
            </script>
        </body>
        </html>
        '''

    return "Template not found", 404


if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)