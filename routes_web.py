"""Веб-маршруты: публичная часть и панель менеджера."""
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

import auth
import services
from errors import AppError
from validators import STATUS_TITLES, validate_login, validate_password

bp = Blueprint("web", __name__)


@bp.route("/")
def index():
    """Главная страница с каталогом продуктов."""
    products = services.list_products()
    return render_template(
        "index.html",
        products=products,
        categories=services.CATEGORY_TITLES,
    )


@bp.route("/product/<int:product_id>")
def product_card(product_id):
    """Карточка банковского продукта с формой заявки."""
    product = services.get_product(product_id)
    return render_template("product.html", product=product)


@bp.route("/product/<int:product_id>/apply", methods=["POST"])
def apply(product_id):
    """Обрабатывает отправку формы заявки."""
    product = services.get_product(product_id)
    try:
        application_id = services.create_application(product_id, request.form)
    except AppError as error:
        flash(error.message, "error")
        return (
            render_template(
                "product.html",
                product=product,
                form=request.form,
                errors=[error.message],
            ),
            400,
        )
    return redirect(url_for("web.success", application_id=application_id))


@bp.route("/success/<int:application_id>")
def success(application_id):
    """Страница подтверждения отправки заявки."""
    application = services.get_application(application_id)
    return render_template("success.html", application=application)


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Вход менеджера в панель управления."""
    if request.method == "POST":
        try:
            login_value = validate_login(request.form.get("login"))
            password = validate_password(request.form.get("password"))
            manager = services.authenticate(login_value, password)
        except AppError as error:
            return render_template("login.html", error=error.message), 401
        auth.login_manager(manager)
        return redirect(url_for("web.admin"))
    return render_template("login.html")


@bp.route("/logout")
def logout():
    """Выход из панели управления."""
    auth.logout_manager()
    return redirect(url_for("web.index"))


@bp.route("/admin")
@auth.login_required
def admin():
    """Список заявок в панели менеджера."""
    status = request.args.get("status") or None
    if status is not None and status not in STATUS_TITLES:
        status = None
    applications = services.list_applications(status=status)
    return render_template(
        "admin.html",
        applications=applications,
        stats=services.application_stats(),
        status_titles=STATUS_TITLES,
        active_status=status,
    )


@bp.route("/admin/application/<int:application_id>")
@auth.login_required
def application_detail(application_id):
    """Карточка заявки в панели менеджера."""
    application = services.get_application(application_id)
    return render_template(
        "application.html",
        application=application,
        status_titles=STATUS_TITLES,
        transitions=services.ALLOWED_TRANSITIONS.get(application["status"], set()),
    )


@bp.route("/admin/application/<int:application_id>/status", methods=["POST"])
@auth.role_required("manager", "admin")
def change_status(application_id):
    """Изменяет статус заявки."""
    manager = auth.current_manager()
    new_status = request.form.get("status")
    try:
        services.change_status(application_id, new_status, manager["id"])
    except AppError as error:
        flash(error.message, "error")
        return redirect(url_for("web.application_detail", application_id=application_id))
    flash("Статус заявки обновлён", "success")
    return redirect(url_for("web.application_detail", application_id=application_id))
