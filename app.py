import os

from flask import Flask, render_template

from config import config_by_name
from extensions import db, login_manager
from routes import register_blueprints
from utils.date_helpers import format_date, format_datetime, time_ago
from utils.helpers import format_currency


def create_app(config_name: str = None) -> Flask:
    """Application factory creating and configuring the StockSwap Flask app."""
    env_name = config_name or os.environ.get("FLASK_ENV", "default")
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name.get(env_name, config_by_name["default"]))

    # Ensure runtime directories exist
    for folder in (
        app.instance_path,
        app.config["PRODUCT_IMAGE_FOLDER"],
        app.config["BUSINESS_DOC_FOLDER"],
        app.config["EXCHANGE_DOC_FOLDER"],
        app.config["REPORT_EXPORT_FOLDER"],
    ):
        os.makedirs(folder, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    # Import models so SQLAlchemy registers metadata before create_all
    import models  # noqa: F401

    register_blueprints(app)
    _register_security_headers(app)
    _register_template_helpers(app)
    _register_error_handlers(app)
    _register_cli_commands(app)

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            from seed_data import seed_demo_data

            seed_demo_data()

    return app



def _register_security_headers(app: Flask) -> None:
    """Attach hardened response headers across all web and JSON responses."""

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        return response


def _register_template_helpers(app: Flask) -> None:
    app.jinja_env.filters["currency"] = format_currency
    app.jinja_env.filters["format_date"] = format_date
    app.jinja_env.filters["format_datetime"] = format_datetime
    app.jinja_env.filters["time_ago"] = time_ago

    @app.context_processor
    def inject_globals():
        return {"app_name": "StockSwap", "currency_symbol": app.config.get("CURRENCY_SYMBOL", "₹")}


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def _register_cli_commands(app: Flask) -> None:
    @app.cli.command("seed")
    def seed_command():
        """Seed categories and realistic B2B demo trade data."""
        from seed_data import seed_demo_data

        if seed_demo_data():
            print("Seeded StockSwap demo database.")
        else:
            print("Database already populated.")

    @app.cli.command("release-expired")
    def release_expired_command():
        """Release stock reservations whose hold expiry has elapsed."""
        from services.stock_reservation import release_expired_reservations

        count = release_expired_reservations()
        print(f"Released {count} expired reservation(s).")


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)



def summarize_marketplace_counts() -> dict[str, int]:
    """Return high-level database entity totals inside an active Flask app context."""
    from models.business import Business
    from models.exchange_request import ExchangeRequest
    from models.listing import Listing
    from models.transaction import Transaction
    from models.user import User

    return {
        "users": User.query.count(),
        "businesses": Business.query.count(),
        "listings": Listing.query.count(),
        "exchanges": ExchangeRequest.query.count(),
        "transactions": Transaction.query.count(),
    }
