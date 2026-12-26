import click

from .extensions import db
from .models import User
from werkzeug.security import generate_password_hash


def register_cli(app):
    @app.cli.command("create-admin")
    @click.option("--email", required=True, help="Admin email address")
    @click.option("--password", required=True, help="Admin plain password (hashed before save)")
    def create_admin(email, password):
        email = email.strip().lower()
        existing = User.query.filter_by(email=email).first()
        if existing is not None:
            existing.role = "admin"
            db.session.commit()
            click.echo(f"Promoted existing user to admin: id={existing.id} email={existing.email} role={existing.role}")
            return
        user = User(email=email, password_hash=generate_password_hash(password), role="admin")
        db.session.add(user)
        db.session.commit()
        click.echo(f"Created admin: id={user.id} email={user.email} role={user.role}")
