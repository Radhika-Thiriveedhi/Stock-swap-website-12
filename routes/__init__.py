from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.business_routes import business_bp
from routes.dashboard_routes import dashboard_bp
from routes.exchange_routes import exchange_bp
from routes.inventory_routes import inventory_bp
from routes.listing_routes import listing_bp
from routes.negotiation_routes import negotiation_bp
from routes.notification_routes import notification_bp
from routes.product_routes import product_bp
from routes.report_routes import report_bp
from routes.search_routes import search_bp
from routes.transaction_routes import transaction_bp


def register_blueprints(app):
    """Attach all StockSwap modular blueprints to the Flask application."""
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(business_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(listing_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(exchange_bp)
    app.register_blueprint(negotiation_bp)
    app.register_blueprint(transaction_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(admin_bp)
