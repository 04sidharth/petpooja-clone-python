from app import create_app
from app.models import db
from datetime import datetime

app = create_app()

# Inject `now` into all Jinja templates
@app.context_processor
def inject_now():
    return {"now": datetime.now()}

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
