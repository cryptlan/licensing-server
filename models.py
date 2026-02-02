from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

db = SQLAlchemy()

class Application(db.Model):
    __tablename__ = 'applications'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    display_name = db.Column(db.String(200), nullable=False)
    version = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    licenses = db.relationship('License', backref='application', lazy=True, cascade='all, delete-orphan')

class License(db.Model):
    __tablename__ = 'licenses'
    
    id = db.Column(db.Integer, primary_key=True)
    app_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False)
    
    # Identificación del equipo
    hwid = db.Column(db.String(256), nullable=False, index=True)
    machine_name = db.Column(db.String(200))
    username = db.Column(db.String(200))
    
    # Estado
    status = db.Column(db.String(20), default='pending')  # pending, active, disabled
    activation_code = db.Column(db.String(20), unique=True)
    
    # Fechas
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    activated_at = db.Column(db.DateTime)
    last_seen = db.Column(db.DateTime)
    
    # Metadata
    ip_address = db.Column(db.String(45))
    app_version = db.Column(db.String(20))
    
    logs = db.relationship('ConnectionLog', backref='license', lazy=True, cascade='all, delete-orphan')
    
    def is_valid(self):
        """Verifica si la licencia es válida"""
        if self.status != 'active':
            return False
        
        # Verificar si pasó el periodo de gracia offline
        if self.last_seen:
            offline_limit = datetime.utcnow() - timedelta(days=7)
            if self.last_seen < offline_limit:
                return False
        
        return True

class ConnectionLog(db.Model):
    __tablename__ = 'connection_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    license_id = db.Column(db.Integer, db.ForeignKey('licenses.id'), nullable=False)
    
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    event_type = db.Column(db.String(50))  # validation, activation_request, etc
    ip_address = db.Column(db.String(45))
    success = db.Column(db.Boolean, default=True)
    details = db.Column(db.Text)
