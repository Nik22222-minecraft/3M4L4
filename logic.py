# logic.py
import sqlite3
import random
from config import DATABASE

class DB_Manager:
    def __init__(self, database=DATABASE):
        self.database = database
        self.create_tables()

    def create_tables(self):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS games (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    genre TEXT NOT NULL,
                    platform TEXT,
                    rating REAL
                )
            ''')
            conn.commit()

    def add_game(self, name, genre, platform=None, rating=None):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute(
                "INSERT INTO games (name, genre, platform, rating) VALUES (?, ?, ?, ?)",
                (name, genre, platform, rating)
            )
            conn.commit()

    def add_many(self, rows):
        """
        rows: list of tuples (name, genre, platform, rating)
        """
        conn = sqlite3.connect(self.database)
        with conn:
            conn.executemany(
                "INSERT INTO games (name, genre, platform, rating) VALUES (?, ?, ?, ?)",
                rows
            )
            conn.commit()

    def get_all_games(self):
        return self.__select_data("SELECT id, name, genre, platform, rating FROM games ORDER BY id")

    def get_game_by_id(self, gid):
        res = self.__select_data("SELECT id, name, genre, platform, rating FROM games WHERE id = ?", (gid,))
        return res[0] if res else None

    def get_games_by_genre(self, genre):
        return self.__select_data(
            "SELECT id, name, genre, platform, rating FROM games WHERE LOWER(genre) = LOWER(?) ORDER BY rating DESC",
            (genre,)
        )

    def get_games_by_platform(self, platform):
        return self.__select_data(
            "SELECT id, name, genre, platform, rating FROM games WHERE LOWER(platform) = LOWER(?) ORDER BY rating DESC",
            (platform,)
        )

    def get_random_game(self, genre=None, platform=None, min_rating=None):
        sql = "SELECT id, name, genre, platform, rating FROM games"
        clauses = []
        params = []
        if genre:
            clauses.append("LOWER(genre) = LOWER(?)")
            params.append(genre)
        if platform:
            clauses.append("LOWER(platform) = LOWER(?)")
            params.append(platform)
        if min_rating is not None:
            clauses.append("rating >= ?")
            params.append(min_rating)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY RANDOM() LIMIT 1"
        res = self.__select_data(sql, tuple(params))
        return res[0] if res else None

    def get_genres(self):
        res = self.__select_data("SELECT DISTINCT genre FROM games")
        return [r[0] for r in res]

    def delete_game(self, gid):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute("DELETE FROM games WHERE id = ?", (gid,))
            conn.commit()

    def update_game(self, gid, name=None, genre=None, platform=None, rating=None):
        # Build dynamic SQL
        parts = []
        params = []
        if name is not None:
            parts.append("name = ?")
            params.append(name)
        if genre is not None:
            parts.append("genre = ?")
            params.append(genre)
        if platform is not None:
            parts.append("platform = ?")
            params.append(platform)
        if rating is not None:
            parts.append("rating = ?")
            params.append(rating)
        if not parts:
            return  # nothing to update
        sql = "UPDATE games SET " + ", ".join(parts) + " WHERE id = ?"
        params.append(gid)
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute(sql, tuple(params))
            conn.commit()

    def fill_sample_data(self):
        # only fill if table is empty
        if self.__select_data("SELECT COUNT(1) FROM games")[0][0] > 0:
            return
        sample = [
            ("Minecraft", "Sandbox", "PC", 9.5),
            ("Fortnite", "Battle Royale", "PC", 8.8),
            ("The Witcher 3", "RPG", "PC", 9.7),
            ("Stardew Valley", "Farming", "PC", 9.2),
            ("Valorant", "Shooter", "PC", 8.9),
            ("Roblox", "Sandbox", "PC", 9.0),
            ("Apex Legends", "Battle Royale", "PC", 8.6),
            ("Hades", "Roguelike", "PC", 9.4),
            ("CS:GO", "Shooter", "PC", 8.7),
            ("Genshin Impact", "Action RPG", "PC", 8.8),
        ]
        self.add_many(sample)

    def __select_data(self, sql, data=tuple()):
        conn = sqlite3.connect(self.database)
        with conn:
            cur = conn.cursor()
            cur.execute(sql, data)
            return cur.fetchall()

# Быстрый тест
if __name__ == "__main__":
    m = DB_Manager()
    m.fill_sample_data()
    print("All games:", m.get_all_games())
    print("Genres:", m.get_genres())
    print("Random:", m.get_random_game())
