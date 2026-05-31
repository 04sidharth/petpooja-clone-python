from flask import Flask
from flask_login import LoginManager
from .models import db, User
from .config import Config

login_manager = LoginManager()

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="../static")
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(user_id)

    # Register blueprints
    from .views.auth        import auth_bp
    from .views.dashboard   import dashboard_bp
    from .views.pos         import pos_bp
    from .views.orders      import orders_bp
    from .views.tables      import tables_bp
    from .views.customers   import customers_bp
    from .views.menu        import menu_bp
    from .views.inventory   import inventory_bp
    from .views.reports     import reports_bp
    from .views.leads       import leads_bp
    from .views.api         import api_bp
    from .views.kds         import kds_bp
    from .views.billing     import billing_bp
    from .views.staff       import staff_bp
    from .views.feedback    import feedback_bp
    from .views.settings    import settings_bp

    for bp in [auth_bp, dashboard_bp, pos_bp, orders_bp, tables_bp,
               customers_bp, menu_bp, inventory_bp, reports_bp, leads_bp,
               api_bp, kds_bp, billing_bp, staff_bp, feedback_bp, settings_bp]:
        app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app
