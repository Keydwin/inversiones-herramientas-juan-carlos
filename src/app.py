from flask import Flask, jsonify
from models import db
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import date
from zoneinfo import ZoneInfo 

# We imported the blueprint from the .py files
from modules.trademark import trademark_blueprint
from modules.product import product_blueprint
from modules.buys import buy_blueprint
from modules.statistics import stats_blueprint
from modules.job_position import job_position_blueprint
from modules.worker import worker_blueprint
from modules.supplier import supplier_blueprint
from modules.login import login_blueprint
from modules.user import user_blueprint
from modules.client import client_blueprint
from modules.sell import sell_blueprint
from modules.deliveries import delivery_blueprint
from modules.journal import journal_blueprint
from modules.nomina import nomina_blueprint, tarea_nomina_automatica
from modules.inventory import inventory_blueprint
from modules.state import state_blueprint
from modules.municipality import municipality_blueprint
from modules.parish import parish_blueprint


app = Flask(__name__)

app.secret_key = 'ClaveSuperArrechisimaeñeñe'

# Configuring the PostgreSQL connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:1234@localhost:5432/SISGE'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# We initialize the database
db.init_app(app)

# We registered the blueprint in the central application

app.register_blueprint(trademark_blueprint)
app.register_blueprint(product_blueprint)
app.register_blueprint(buy_blueprint)
app.register_blueprint(stats_blueprint)
app.register_blueprint(job_position_blueprint)
app.register_blueprint(worker_blueprint)
app.register_blueprint(supplier_blueprint)
app.register_blueprint(login_blueprint)
app.register_blueprint(user_blueprint)
app.register_blueprint(client_blueprint)
app.register_blueprint(sell_blueprint)
app.register_blueprint(delivery_blueprint)
app.register_blueprint(journal_blueprint)
app.register_blueprint(nomina_blueprint)
app.register_blueprint(inventory_blueprint)
app.register_blueprint(state_blueprint)
app.register_blueprint(municipality_blueprint)
app.register_blueprint(parish_blueprint)

# PostgreSQL tables are created if they are not already created
with app.app_context():
    db.create_all()

zona_horaria_gmt4 = ZoneInfo("America/Caracas")
scheduler = BackgroundScheduler(demon=True)
""" '15,16,17,1,2,3,last' """
scheduler.add_job(  
    func=tarea_nomina_automatica, 
    trigger='cron', 
    day=5, 
    hour=5, 
    minute=57,
    id='nomina_quincena_1',
    timezone=zona_horaria_gmt4,
    args=[app]
)
scheduler.start()

if __name__ == '__main__':
    app.run(debug=True)