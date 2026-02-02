from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from models import db, Application, License, ConnectionLog
from config import Config
from notifications import NotificationManager
from datetime import datetime
import secrets
import string

app = Flask(__name__)
app.config.from_object(Config)

# Inicializar base de datos
db.init_app(app)

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Usuario admin simple (sin DB)
class User(UserMixin):
    def __init__(self, id):
        self.id = id

@login_manager.user_loader
def load_user(user_id):
    if user_id == "admin":
        return User("admin")
    return None

# Notificaciones
notifier = NotificationManager()

# ==================== UTILIDADES ====================

def generate_activation_code():
    """Genera código de activación tipo ABC-123-XYZ"""
    part1 = ''.join(secrets.choice(string.ascii_uppercase) for _ in range(3))
    part2 = ''.join(secrets.choice(string.digits) for _ in range(3))
    part3 = ''.join(secrets.choice(string.ascii_uppercase) for _ in range(3))
    return f"{part1}-{part2}-{part3}"

def get_client_ip():
    """Obtiene IP real del cliente (detrás de proxy)"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0]
    return request.remote_addr

# ==================== API ENDPOINTS ====================

@app.route('/api/validate', methods=['POST'])
def api_validate():
    """
    Validación de licencia desde la aplicación cliente.
    
    POST /api/validate
    {
        "app_name": "OCR_SSJJ",
        "app_version": "2.3",
        "hwid": "ABC123...",
        "machine_name": "PC-OFICINA-01",
        "username": "jsanchez"
    }
    """
    data = request.get_json()
    
    # Validar datos requeridos
    required_fields = ['app_name', 'hwid', 'machine_name', 'username']
    if not all(field in data for field in required_fields):
        return jsonify({'valid': False, 'error': 'Datos incompletos'}), 400
    
    app_name = data['app_name']
    hwid = data['hwid']
    machine_name = data['machine_name']
    username = data['username']
    app_version = data.get('app_version', 'unknown')
    
    # Buscar aplicación
    application = Application.query.filter_by(name=app_name).first()
    if not application:
        # Crear aplicación automáticamente si no existe
        application = Application(
            name=app_name,
            display_name=app_name,
            version=app_version
        )
        db.session.add(application)
        db.session.commit()
    
    # Buscar licencia existente
    license = License.query.filter_by(
        app_id=application.id,
        hwid=hwid
    ).first()
    
    ip_address = get_client_ip()
    
    if license:
        # Licencia existe
        if license.status == 'active':
            # Actualizar última conexión
            license.last_seen = datetime.utcnow()
            license.ip_address = ip_address
            license.app_version = app_version
            
            # Log de conexión
            log = ConnectionLog(
                license_id=license.id,
                event_type='validation_success',
                ip_address=ip_address,
                success=True
            )
            db.session.add(log)
            db.session.commit()
            
            return jsonify({
                'valid': True,
                'status': 'active',
                'machine_name': license.machine_name,
                'activated_at': license.activated_at.isoformat() if license.activated_at else None
            })
        
        elif license.status == 'pending':
            # Pendiente de activación
            return jsonify({
                'valid': False,
                'status': 'pending',
                'activation_code': license.activation_code,
                'message': 'Licencia pendiente de activación'
            })
        
        else:  # disabled
            # Log de intento bloqueado
            log = ConnectionLog(
                license_id=license.id,
                event_type='validation_denied_disabled',
                ip_address=ip_address,
                success=False
            )
            db.session.add(log)
            db.session.commit()
            
            return jsonify({
                'valid': False,
                'status': 'disabled',
                'message': 'Licencia desactivada por el administrador'
            })
    
    else:
        # Licencia NO existe - crear solicitud nueva
        activation_code = generate_activation_code()
        
        new_license = License(
            app_id=application.id,
            hwid=hwid,
            machine_name=machine_name,
            username=username,
            status='pending',
            activation_code=activation_code,
            ip_address=ip_address,
            app_version=app_version
        )
        db.session.add(new_license)
        
        # Log de solicitud
        log = ConnectionLog(
            license=new_license,
            event_type='activation_request',
            ip_address=ip_address,
            success=True,
            details=f'Nueva solicitud desde {machine_name}'
        )
        db.session.add(log)
        db.session.commit()
        
        # Enviar notificaciones
        notifier.notify_activation_request(
            app_name=application.display_name,
            machine_name=machine_name,
            username=username,
            activation_code=activation_code,
            hwid=hwid
        )
        
        return jsonify({
            'valid': False,
            'status': 'pending',
            'activation_code': activation_code,
            'message': 'Solicitud de activación creada. Contacta al administrador con el código de activación.'
        })

# ==================== PANEL WEB - AUTENTICACIÓN ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login del administrador"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == Config.ADMIN_USERNAME and password == Config.ADMIN_PASSWORD:
            user = User("admin")
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Credenciales incorrectas')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ==================== PANEL WEB - DASHBOARD ====================

@app.route('/')
@login_required
def dashboard():
    """Dashboard principal"""
    applications = Application.query.all()
    
    # Estadísticas generales
    stats = {
        'total_apps': len(applications),
        'total_licenses': License.query.count(),
        'active_licenses': License.query.filter_by(status='active').count(),
        'pending_licenses': License.query.filter_by(status='pending').count(),
    }
    
    # Detalles por aplicación
    app_details = []
    for app in applications:
        app_details.append({
            'id': app.id,
            'name': app.display_name,
            'version': app.version,
            'total_licenses': len(app.licenses),
            'active': sum(1 for lic in app.licenses if lic.status == 'active'),
            'pending': sum(1 for lic in app.licenses if lic.status == 'pending'),
            'disabled': sum(1 for lic in app.licenses if lic.status == 'disabled'),
        })
    
    return render_template('dashboard.html', stats=stats, applications=app_details)

@app.route('/app/<int:app_id>')
@login_required
def app_detail(app_id):
    """Detalle de una aplicación específica"""
    application = Application.query.get_or_404(app_id)
    licenses = License.query.filter_by(app_id=app_id).order_by(License.created_at.desc()).all()
    
    return render_template('app_detail.html', application=application, licenses=licenses)

# ==================== API PANEL - GESTIÓN LICENCIAS ====================

@app.route('/api/admin/activate/<int:license_id>', methods=['POST'])
@login_required
def admin_activate_license(license_id):
    """Activar licencia desde el panel"""
    license = License.query.get_or_404(license_id)
    
    if license.status == 'pending':
        license.status = 'active'
        license.activated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Licencia activada correctamente'})
    
    return jsonify({'success': False, 'message': 'La licencia no está en estado pendiente'}), 400

@app.route('/api/admin/deactivate/<int:license_id>', methods=['POST'])
@login_required
def admin_deactivate_license(license_id):
    """Desactivar licencia desde el panel"""
    license = License.query.get_or_404(license_id)
    
    license.status = 'disabled'
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Licencia desactivada correctamente'})

@app.route('/api/admin/delete/<int:license_id>', methods=['DELETE'])
@login_required
def admin_delete_license(license_id):
    """Eliminar licencia completamente"""
    license = License.query.get_or_404(license_id)
    
    db.session.delete(license)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Licencia eliminada correctamente'})

@app.route('/api/admin/licenses')
@login_required
def admin_get_licenses():
    """Obtener todas las licencias (para tabla dinámica)"""
    app_id = request.args.get('app_id', type=int)
    status = request.args.get('status')
    
    query = License.query
    
    if app_id:
        query = query.filter_by(app_id=app_id)
    if status:
        query = query.filter_by(status=status)
    
    licenses = query.order_by(License.created_at.desc()).all()
    
    result = []
    for lic in licenses:
        result.append({
            'id': lic.id,
            'app_name': lic.application.display_name,
            'machine_name': lic.machine_name,
            'username': lic.username,
            'status': lic.status,
            'activation_code': lic.activation_code,
            'created_at': lic.created_at.isoformat(),
            'activated_at': lic.activated_at.isoformat() if lic.activated_at else None,
            'last_seen': lic.last_seen.isoformat() if lic.last_seen else None,
            'ip_address': lic.ip_address,
            'hwid': lic.hwid[:20] + '...' if len(lic.hwid) > 20 else lic.hwid,
        })
    
    return jsonify(result)

# ==================== INICIALIZACIÓN ====================

@app.route('/api/health')
def health_check():
    """Health check para Render y UptimeRobot"""
    return jsonify({'status': 'ok', 'timestamp': datetime.utcnow().isoformat()})

@app.before_request
def create_tables():
    """Crear tablas en la primera petición"""
    if not hasattr(app, 'tables_created'):
        with app.app_context():
            db.create_all()
            app.tables_created = True

@app.cli.command('init-db')
def init_db():
    """Inicializar base de datos (comando CLI)"""
    db.create_all()
    print("Base de datos inicializada correctamente")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
