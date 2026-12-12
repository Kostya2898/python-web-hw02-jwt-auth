from datetime import datetime, timedelta
import random

from sqlalchemy import delete

from app.database import SessionLocal
from app.models import Category, Exchange, ExchangeStatus, Skill, User
from app.security import hash_password

DEFAULT_PASSWORD = "skillswap123"

USERS = [
    ("olena", "olena@example.com", "Олена Коваль", "+380671112233", "Київ"),
    ("max_dev", "max@example.com", "Максим Бондар", "+380502223344", "Львів"),
    ("iryna", "iryna@example.com", "Ірина Шевчук", "+380933334455", "Одеса"),
    ("taras", "taras@example.com", "Тарас Мельник", "+380674445566", "Харків"),
    ("sofia", "sofia@example.com", "Софія Ткаченко", "+380995556677", "Дніпро"),
    ("andrii", "andrii@example.com", "Андрій Кравець", "+380636667788", "Київ"),
]

CATEGORIES = {
    "Програмування": "Мови програмування, фреймворки, бази даних",
    "Мови": "Іноземні мови та розмовна практика",
    "Музика": "Гра на інструментах, вокал, теорія музики",
    "Дизайн": "Графічний дизайн, UI/UX, ілюстрація",
}

SKILLS = [
    ("olena", "Python", "Програмування", "expert"),
    ("olena", "Англійська", "Мови", "intermediate"),
    ("max_dev", "JavaScript", "Програмування", "expert"),
    ("max_dev", "Гітара", "Музика", "beginner"),
    ("iryna", "Figma", "Дизайн", "expert"),
    ("iryna", "Python", "Програмування", "beginner"),
    ("taras", "Англійська", "Мови", "expert"),
    ("taras", "SQL", "Програмування", "intermediate"),
    ("sofia", "Фортепіано", "Музика", "expert"),
    ("sofia", "Польська", "Мови", "intermediate"),
    ("andrii", "Гітара", "Музика", "expert"),
    ("andrii", "Photoshop", "Дизайн", "intermediate"),
]


def run():
    random.seed(40)
    db = SessionLocal()
    for model in (Exchange, Skill, Category, User):
        db.execute(delete(model))
    db.commit()

    categories = {name: Category(name=name, description=desc) for name, desc in CATEGORIES.items()}
    db.add_all(categories.values())

    password_hash = hash_password(DEFAULT_PASSWORD)
    users = {}
    for username, email, full_name, phone, location in USERS:
        users[username] = User(
            username=username,
            email=email,
            hashed_password=password_hash,
            full_name=full_name,
            phone=phone,
            location=location,
            avatar_url=f"https://i.pravatar.cc/150?u={username}",
        )
    db.add_all(users.values())
    db.flush()

    skills = []
    for owner, name, category, level in SKILLS:
        skills.append(Skill(name=name, level=level, owner=users[owner], category=categories[category]))
    db.add_all(skills)
    db.flush()

    statuses = [s.value for s in ExchangeStatus]
    weights = [2, 2, 1, 4, 1]
    now = datetime.now()
    created = 0
    while created < 30:
        offered, requested = random.sample(skills, 2)
        if offered.owner_id == requested.owner_id:
            continue
        db.add(
            Exchange(
                requester_id=offered.owner_id,
                provider_id=requested.owner_id,
                offered_skill_id=offered.id,
                requested_skill_id=requested.id,
                status=random.choices(statuses, weights)[0],
                message=f"Пропоную {offered.name} в обмін на {requested.name}",
                created_at=now - timedelta(days=random.randint(0, 60), hours=random.randint(0, 23)),
            )
        )
        created += 1

    db.commit()
    db.close()
    print("Тестові дані додано: 6 користувачів, 12 навичок, 4 категорії, 30 обмінів")
    print(f"Пароль для всіх тестових користувачів: {DEFAULT_PASSWORD}")


if __name__ == "__main__":
    run()
