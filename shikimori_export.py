import requests
import time
import sys
import argparse

# ================= ОБРАБОТКА АРГУМЕНТОВ =================
parser = argparse.ArgumentParser(description="Скрипт для выгрузки оценок с Shikimori")
parser.add_argument("nickname", help="Никнейм пользователя на Shikimori (например: 69raccoon96)")
args = parser.parse_args()

# ================= НАСТРОЙКИ =================
NICKNAME = args.nickname
DOMAIN = "shikimori.io"
USER_AGENT = f"MyShikimoriExporter/3.0 (script by {NICKNAME})"
LIMIT = 50
# =============================================

HEADERS = {
    "User-Agent": USER_AGENT,
    "Content-Type": "application/json",
    "Accept": "application/json"
}

URL = f"https://{DOMAIN}/api/graphql"

def get_exact_user_id(nickname):
    print(f"Ищем точный ID для пользователя '{nickname}' на {DOMAIN}...")

    query = """
    query FindUser($search: String!) {
      users(search: $search, limit: 50) {
        id
        nickname
      }
    }
    """

    response = requests.post(
        URL,
        headers=HEADERS,
        json={"query": query, "variables": {"search": nickname}}
    )

    if response.status_code != 200:
        print(f"❌ Ошибка соединения: {response.status_code}")
        sys.exit(1)

    users = response.json().get("data", {}).get("users", [])

    for u in users:
        if u["nickname"].lower() == nickname.lower():
            print(f"✓ Найден точный профиль! Ник: {u['nickname']} | ID: {u['id']}")
            return u["id"]

    print(f"❌ Пользователь '{nickname}' не найден.")
    sys.exit(1)

def get_grouped_anime_scores(user_id):
    """Скачивает список аниме и группирует их по статусам"""

    # Словарь для распределения аниме по категориям
    grouped_scores = {
        "watching": [],
        "completed": [],
        "dropped": [],
        "planned": [],
        "rewatching": [],
        "on_hold": []
    }

    page = 1

    # Оставили только оценку, статус и название (русское + английское на всякий случай)
    query = """
    query GetMyAnimeScores($userId: ID!, $page: PositiveInt!, $limit: PositiveInt!) {
      userRates(userId: $userId, page: $page, limit: $limit, targetType: Anime) {
        score
        status
        anime {
          name
          russian
        }
      }
    }
    """

    print("Начинаем выгрузку вашего списка аниме...")

    while True:
        variables = {
            "userId": str(user_id),
            "page": page,
            "limit": LIMIT
        }

        response = requests.post(
            URL,
            headers=HEADERS,
            json={"query": query, "variables": variables}
        )

        if response.status_code != 200:
            print(f"❌ Ошибка API на странице {page}")
            break

        data = response.json()
        rates = data.get("data", {}).get("userRates", [])

        if not rates:
            break

        for rate in rates:
            anime_info = rate.get("anime") or {}

            # Берем русское название, если оно пустое — берем английское/романдзи
            name = anime_info.get("russian") or anime_info.get("name") or "Без названия"
            score = rate.get("score")
            status = rate.get("status")

            # Добавляем в нужную категорию
            if status in grouped_scores:
                grouped_scores[status].append(f"{name} - {score}")

        print(f"  Обработана страница {page}...")
        page += 1
        time.sleep(1)

    return grouped_scores

def save_to_txt(grouped_scores, filename="my_anime_scores.txt"):
    """Сохраняем данные в текстовый файл с разбиением по категориям"""

    # Как статусы из API переводятся в ваши заголовки
    # (добавил "смотрю" на случай, если у вас есть тайтлы в процессе)
    status_titles = {
        "completed": "Просмотрено",
        "dropped": "Брошено",
        "planned": "Запланировано",
        "rewatching": "Пересматриваю",
        "on_hold": "Отложено",
        "watching": "Смотрю"
    }

    total_saved = 0

    with open(filename, 'w', encoding='utf-8') as f:
        for status_key, title in status_titles.items():
            animes = grouped_scores.get(status_key, [])

            # Если в этой категории есть аниме — записываем её
            if animes:
                f.write(f"{title}\n")
                for anime in animes:
                    f.write(f"{anime}\n")
                f.write("\n") # Пустая строка после категории

                total_saved += len(animes)

    print(f"✓ Загрузка завершена. Всего сохранено тайтлов: {total_saved}")
    print(f"💾 Данные успешно сохранены в файл: {filename}")

if __name__ == "__main__":
    user_id = get_exact_user_id(NICKNAME)
    time.sleep(1)

    grouped_scores = get_grouped_anime_scores(user_id)

    # Формируем имя файла на основе никнейма
    output_filename = f"{NICKNAME}_anime_scores.txt"
    save_to_txt(grouped_scores, output_filename)
