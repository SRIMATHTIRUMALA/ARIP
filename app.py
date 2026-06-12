import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import Config
from extensions import socketio
from routes.research_routes import research_bp
from routes.report_routes import report_bp
from routes.api_routes import api_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    socketio.init_app(app, cors_allowed_origins="*")
    app.register_blueprint(research_bp)
    app.register_blueprint(report_bp, url_prefix="/report")
    app.register_blueprint(api_bp, url_prefix="/api")
    return app

if __name__ == "__main__":
    app = create_app()
    socketio.run(app, debug=True, host="0.0.0.0", port=5000, use_reloader=False)