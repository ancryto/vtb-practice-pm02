"""Наполнение демонстрационной базы данными для скриншотов."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app  # noqa: E402
import services  # noqa: E402

DEMO = [
    (1, "Смирнова Анна", "+79131112233", "a.smirnova@mail.ru", 150000, 36,
     "Интересует карта с кэшбэком на АЗС"),
    (2, "Кузнецов Дмитрий", "+79232223344", "d.kuznetsov@yandex.ru", 3500000, 240,
     "Семейная ипотека, двое детей"),
    (2, "Морозова Елена", "+79343334455", "e.morozova@gmail.com", 2100000, 180,
     "Новостройка, нужна консультация"),
    (3, "Волков Игорь", "+79454445566", "i.volkov@mail.ru", 400000, 12,
     "Хочу разместить свободные средства"),
    (4, "Павлова Ольга", "+79565556677", "o.pavlova@list.ru", 500000, 48,
     "Ремонт квартиры"),
    (1, "Соколов Артём", "+79676667788", "a.sokolov@bk.ru", 90000, 12,
     ""),
    (4, "Фёдорова Мария", "+79787778899", "m.fedorova@mail.ru", 250000, 24,
     "Досрочное погашение планируется"),
    (2, "Никитин Павел", "+79898889900", "p.nikitin@mail.ru", 1800000, 120,
     "Вторичное жильё"),
]


def main():
    app = create_app()
    with app.app_context():
        import db
        db.execute("DELETE FROM audit_log")
        db.execute("DELETE FROM application")
        manager = services.authenticate("manager", "manager123")
        ids = []
        for product_id, name, phone, email, amount, term, comment in DEMO:
            app_id = services.create_application(
                product_id,
                {
                    "client_name": name,
                    "phone": phone,
                    "email": email,
                    "amount": str(amount),
                    "term": str(term),
                    "comment": comment,
                },
            )
            ids.append(app_id)
        # Проставляем разные статусы, чтобы на скриншоте были все состояния.
        services.change_status(ids[0], "in_work", manager["id"])
        services.change_status(ids[1], "in_work", manager["id"])
        services.change_status(ids[1], "approved", manager["id"])
        services.change_status(ids[2], "rejected", manager["id"])
        services.change_status(ids[4], "in_work", manager["id"])
        print("demo data ready:", len(ids), "applications")


if __name__ == "__main__":
    main()
