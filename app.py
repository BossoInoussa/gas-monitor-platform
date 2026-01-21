from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import csv
import io
import os
from functools import wraps

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gas_monitor.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'votre-cle-secrete-tres-longue-et-aleatoire-12345'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

db = SQLAlchemy(app)

# MODÈLES
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100))
    receive_alerts = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'receive_alerts': self.receive_alerts
        }

class SensorReading(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    value = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20))
    
    def to_dict(self):
        return {
            'id': self.id,
            'value': self.value,
            'timestamp': self.timestamp.isoformat(),
            'status': self.status
        }

class Configuration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(50), unique=True, nullable=False)
    value = db.Column(db.String(200))
    
    @staticmethod
    def get_value(key, default=None):
        config = Configuration.query.filter_by(key=key).first()
        return config.value if config else default
    
    @staticmethod
    def set_value(key, value):
        config = Configuration.query.filter_by(key=key).first()
        if config:
            config.value = value
        else:
            config = Configuration(key=key, value=value)
            db.session.add(config)
        db.session.commit()

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    value = db.Column(db.Float, nullable=False)
    threshold = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    email_sent = db.Column(db.Boolean, default=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'value': self.value,
            'threshold': self.threshold,
            'timestamp': self.timestamp.isoformat(),
            'email_sent': self.email_sent
        }

# DÉCORATEUR
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# EMAIL
def send_alert_email(value, threshold):
    users = User.query.filter_by(receive_alerts=True).all()
    
    smtp_server = Configuration.get_value('smtp_server', 'smtp.gmail.com')
    smtp_port = int(Configuration.get_value('smtp_port', '587'))
    sender_email = Configuration.get_value('sender_email')
    sender_password = Configuration.get_value('sender_password')
    
    if not sender_email or not sender_password:
        print("Configuration email manquante")
        return False
    
    success = True
    for user in users:
        try:
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = user.email
            msg['Subject'] = 'ALERTE GAZ - Concentration Critique'
            
            body = f"""
            <html>
            <body>
                <h2>ALERTE DE SECURITE GAZ</h2>
                <p><strong>Concentration detectee:</strong> {value:.1f} ppm</p>
                <p><strong>Seuil configure:</strong> {threshold:.1f} ppm</p>
                <p><strong>Heure:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                <p>Verifiez immediatement la zone surveillee.</p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.send_message(msg)
            
            print(f"Email envoye a {user.email}")
            
        except Exception as e:
            print(f"Erreur email pour {user.email}: {e}")
            success = False
    
    return success

def check_threshold(value):
    threshold = float(Configuration.get_value('threshold', 700))
    
    print(f"Valeur recue: {value:.1f} | Seuil: {threshold:.1f}")
    
    if value >= threshold:
        status = 'DANGER'
        
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        recent_alert = Alert.query.filter(
            Alert.timestamp > five_min_ago,
            Alert.email_sent == True
        ).first()
        
        alert = Alert(value=value, threshold=threshold)
        
        if not recent_alert:
            email_sent = send_alert_email(value, threshold)
            alert.email_sent = email_sent
            if email_sent:
                print(f"Email d'alerte envoye - Valeur: {value:.1f}")
        else:
            alert.email_sent = False
            print(f"Email non envoye (alerte recente existe)")
        
        db.session.add(alert)
        db.session.commit()
        
    elif value >= threshold * 0.857:
        status = 'ATTENTION'
        print(f"ATTENTION - Valeur: {value:.1f}")
    else:
        status = 'NORMAL'
        print(f"NORMAL - Valeur: {value:.1f}")
    
    return status

# ROUTES AUTHENTIFICATION
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        
        email = data.get('email')
        password = data.get('password')
        name = data.get('name', '')
        
        if User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'error': 'Email deja utilise'}), 400
        
        user = User(email=email, name=name)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Compte cree avec succes'})
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        
        email = data.get('email')
        password = data.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session.permanent = True
            return jsonify({'success': True})
        
        return jsonify({'success': False, 'error': 'Email ou mot de passe incorrect'}), 401
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

# ROUTES PRINCIPALES
@app.route('/')
@login_required
def index():
    return render_template('dashboard.html')

@app.route('/data-page')
@login_required
def data_page():
    return render_template('data.html')

@app.route('/settings')
@login_required
def settings():
    return render_template('settings.html')

# API SENSOR - ROUTE PRINCIPALE POUR RECEVOIR LES DONNÉES
@app.route('/api/sensor/data', methods=['POST'])
def receive_sensor_data():
    try:
        data = request.get_json()
        value = float(data.get('value', 0))
        
        print(f"\n>>> NOUVELLE DONNEE RECUE <<<")
        print(f"Valeur: {value:.1f}")
        print(f"Timestamp: {datetime.now().strftime('%H:%M:%S')}")
        
        status = check_threshold(value)
        
        reading = SensorReading(value=value, status=status)
        db.session.add(reading)
        db.session.commit()
        
        print(f"Status: {status}")
        print(f"Enregistre en BDD (ID: {reading.id})\n")
        
        return jsonify({
            'success': True,
            'message': 'Donnees enregistrees',
            'status': status,
            'reading_id': reading.id
        }), 201
        
    except Exception as e:
        print(f"ERREUR lors de la reception: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

# API DONNÉES
@app.route('/api/data/latest', methods=['GET'])
def get_latest_data():
    try:
        reading = SensorReading.query.order_by(SensorReading.timestamp.desc()).first()
        if reading:
            print(f"Envoi derniere donnee: {reading.value:.1f} (Status: {reading.status})")
            return jsonify(reading.to_dict()), 200
        print("Aucune donnee disponible")
        return jsonify({'message': 'Aucune donnee'}), 404
    except Exception as e:
        print(f"Erreur get_latest_data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/all', methods=['GET'])
def get_all_data():
    try:
        limit = request.args.get('limit', 100, type=int)
        readings = SensorReading.query.order_by(
            SensorReading.timestamp.desc()
        ).limit(limit).all()
        
        print(f"Envoi de {len(readings)} donnees")
        return jsonify([r.to_dict() for r in readings]), 200
    except Exception as e:
        print(f"Erreur get_all_data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_statistics():
    try:
        total = SensorReading.query.count()
        
        if total == 0:
            return jsonify({'total': 0, 'max': 0, 'min': 0, 'avg': 0}), 200
        
        readings = SensorReading.query.all()
        values = [r.value for r in readings]
        
        stats = {
            'total': total,
            'max': max(values),
            'min': min(values),
            'avg': sum(values) / len(values)
        }
        
        print(f"Stats: {stats}")
        return jsonify(stats), 200
    except Exception as e:
        print(f"Erreur get_statistics: {e}")
        return jsonify({'error': str(e)}), 500

# API CONFIGURATION
@app.route('/api/config/threshold', methods=['GET', 'POST'])
def manage_threshold():
    if request.method == 'POST':
        data = request.get_json()
        threshold = data.get('threshold')
        Configuration.set_value('threshold', str(threshold))
        print(f"Seuil mis a jour: {threshold}")
        return jsonify({'success': True, 'threshold': threshold}), 200
    
    threshold = Configuration.get_value('threshold', 700)
    return jsonify({'threshold': float(threshold)}), 200

@app.route('/api/config/email', methods=['GET', 'POST'])
@login_required
def manage_email_config():
    if request.method == 'POST':
        data = request.get_json()
        
        Configuration.set_value('smtp_server', data.get('smtp_server', 'smtp.gmail.com'))
        Configuration.set_value('smtp_port', str(data.get('smtp_port', 587)))
        Configuration.set_value('sender_email', data.get('sender_email', ''))
        Configuration.set_value('sender_password', data.get('sender_password', ''))
        
        return jsonify({'success': True}), 200
    
    return jsonify({
        'smtp_server': Configuration.get_value('smtp_server', 'smtp.gmail.com'),
        'smtp_port': int(Configuration.get_value('smtp_port', '587')),
        'sender_email': Configuration.get_value('sender_email', '')
    }), 200

@app.route('/api/user/settings', methods=['GET', 'POST'])
@login_required
def user_settings():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        data = request.get_json()
        
        user.name = data.get('name', user.name)
        user.receive_alerts = data.get('receive_alerts', user.receive_alerts)
        
        db.session.commit()
        return jsonify({'success': True}), 200
    
    return jsonify(user.to_dict()), 200

@app.route('/api/alerts', methods=['GET'])
@login_required
def get_alerts():
    try:
        limit = request.args.get('limit', 50, type=int)
        alerts = Alert.query.order_by(Alert.timestamp.desc()).limit(limit).all()
        return jsonify([a.to_dict() for a in alerts]), 200
    except Exception as e:
        print(f"Erreur get_alerts: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/csv', methods=['GET'])
@login_required
def export_csv():
    try:
        readings = SensorReading.query.order_by(SensorReading.timestamp.desc()).all()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Timestamp', 'Value', 'Status'])
        
        for r in readings:
            writer.writerow([
                r.id,
                r.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                r.value,
                r.status
            ])
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'gas_monitor_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        )
    except Exception as e:
        print(f"Erreur export_csv: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/clear', methods=['DELETE'])
@login_required
def clear_data():
    try:
        SensorReading.query.delete()
        Alert.query.delete()
        db.session.commit()
        print("Toutes les donnees effacees")
        return jsonify({'success': True, 'message': 'Donnees effacees'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"Erreur clear_data: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# INITIALISATION
def init_database():
    with app.app_context():
        db.create_all()
        
        if not Configuration.get_value('threshold'):
            Configuration.set_value('threshold', '700')
        
        print("=" * 50)
        print("Base de donnees initialisee")
        
        count = SensorReading.query.count()
        print(f"Donnees en BDD: {count}")
        print("=" * 50)

if __name__ == '__main__':
    init_database()
    print("\n" + "=" * 50)
    print("SERVEUR DEMARRE SUR http://localhost:5000")
    print("En attente de donnees du capteur...")
    print("=" * 50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)