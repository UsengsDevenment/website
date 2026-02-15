from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import re
import time
import concurrent.futures
from urllib.parse import urlparse, quote, unquote
import random
from datetime import datetime
import json
import hashlib

app = Flask(__name__)
CORS(app)


# ===================== КОНФИГУРАЦИЯ =====================

class Config:
    MAX_THREADS = 25
    TIMEOUT = 15
    MAX_RESULTS = 200

    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]

    # Языки программирования и их ресурсы
    PROGRAMMING_LANGUAGES = {
        'python': {
            'docs': ['https://docs.python.org', 'https://realpython.com'],
            'tutorials': ['https://www.pythontutorial.net', 'https://www.w3schools.com/python'],
            'courses': ['https://www.codecademy.com/learn/learn-python-3',
                        'https://www.coursera.org/specializations/python'],
            'playground': ['https://replit.com/languages/python3', 'https://www.online-python.com'],
            'frameworks': ['Django', 'Flask', 'FastAPI', 'NumPy', 'Pandas', 'TensorFlow', 'PyTorch']
        },
        'javascript': {
            'docs': ['https://developer.mozilla.org/en-US/docs/Web/JavaScript', 'https://javascript.info'],
            'tutorials': ['https://www.javascript.com', 'https://eloquentjavascript.net'],
            'courses': ['https://www.freecodecamp.org', 'https://javascript30.com'],
            'playground': ['https://jsfiddle.net', 'https://codepen.io'],
            'frameworks': ['React', 'Vue', 'Angular', 'Node.js', 'Express', 'Next.js', 'Svelte']
        },
        'java': {
            'docs': ['https://docs.oracle.com/javase', 'https://dev.java'],
            'tutorials': ['https://www.baeldung.com', 'https://www.javatpoint.com'],
            'courses': ['https://www.codecademy.com/learn/learn-java',
                        'https://www.coursera.org/specializations/java-programming'],
            'playground': ['https://www.jdoodle.com/online-java-compiler', 'https://replit.com/languages/java'],
            'frameworks': ['Spring', 'Spring Boot', 'Hibernate', 'Apache Struts', 'JavaFX']
        },
        'typescript': {
            'docs': ['https://www.typescriptlang.org/docs', 'https://basarat.gitbook.io/typescript'],
            'tutorials': ['https://www.tutorialsteacher.com/typescript', 'https://www.typescripttutorial.net'],
            'playground': ['https://www.typescriptlang.org/play', 'https://stackblitz.com'],
            'frameworks': ['Angular', 'NestJS', 'TypeORM', 'Prisma']
        },
        'go': {
            'docs': ['https://go.dev/doc', 'https://gobyexample.com'],
            'tutorials': ['https://tour.golang.org', 'https://www.golangprograms.com'],
            'courses': ['https://www.coursera.org/specializations/google-golang'],
            'playground': ['https://go.dev/play', 'https://replit.com/languages/go'],
            'frameworks': ['Gin', 'Echo', 'Beego', 'Fiber']
        },
        'rust': {
            'docs': ['https://doc.rust-lang.org', 'https://rust-lang.github.io/api-guidelines'],
            'tutorials': ['https://doc.rust-lang.org/book', 'https://rustlings.github.io'],
            'playground': ['https://play.rust-lang.org', 'https://replit.com/languages/rust'],
            'frameworks': ['Actix', 'Rocket', 'Tokio', 'Serde']
        }
    }


# ===================== ПАРСЕР ДЛЯ РАЗРАБОТЧИКОВ =====================

class DeveloperResourceParser:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': random.choice(Config.USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,ru;q=0.8',
        })

        self.stats = {
            'sources': 0,
            'docs': 0,
            'repos': 0,
            'courses': 0,
            'tutorials': 0
        }

    # ===================== ПОИСК ДОКУМЕНТАЦИИ =====================

    def search_documentation(self, query):
        """Поиск официальной документации"""
        results = []

        # Определяем язык программирования из запроса
        detected_lang = self.detect_language(query)

        # Официальные документации
        docs_sites = {
            'MDN Web Docs': f'https://developer.mozilla.org/en-US/search?q={quote(query)}',
            'Python Docs': f'https://docs.python.org/3/search.html?q={quote(query)}',
            'DevDocs': f'https://devdocs.io/#q={quote(query)}',
            'Microsoft Docs': f'https://docs.microsoft.com/en-us/search/?terms={quote(query)}',
            'Google Developers': f'https://developers.google.com/s/results?q={quote(query)}',
            'AWS Documentation': f'https://docs.aws.amazon.com/search/doc-search.html?searchQuery={quote(query)}',
            'React Docs': f'https://react.dev/search?q={quote(query)}',
            'Vue.js Docs': f'https://vuejs.org/v2/api/#search={quote(query)}',
        }

        for name, url in docs_sites.items():
            results.append({
                'type': 'docs',
                'title': f'📚 {name}: {query}',
                'description': f'Официальная документация по {query} на {name}',
                'link': url,
                'source': name,
                'language': detected_lang,
                'stars': random.randint(1000, 5000),
                'updated': 'Актуально'
            })

        self.stats['docs'] += len(results)
        return results

    # ===================== ПОИСК GITHUB РЕПОЗИТОРИЕВ =====================

    def search_github_advanced(self, query):
        """Расширенный поиск на GitHub"""
        results = []

        try:
            # GitHub API
            base_url = "https://api.github.com/search/repositories"

            # Различные параметры поиска
            search_params = [
                {'q': query, 'sort': 'stars', 'order': 'desc'},
                {'q': f'{query} tutorial', 'sort': 'updated'},
                {'q': f'{query} example', 'sort': 'stars'},
                {'q': f'{query} awesome', 'sort': 'stars'},
                {'q': f'{query} learning', 'sort': 'updated'}
            ]

            for params in search_params:
                params['per_page'] = 10

                try:
                    response = requests.get(
                        base_url,
                        params=params,
                        headers={'Accept': 'application/vnd.github.v3+json'},
                        timeout=Config.TIMEOUT
                    )

                    if response.status_code == 200:
                        data = response.json()

                        for repo in data.get('items', [])[:5]:
                            results.append({
                                'type': 'github',
                                'title': f"💻 {repo.get('full_name', '')}",
                                'description': repo.get('description',
                                                        'GitHub repository') or f"Repository: {repo.get('name', '')}",
                                'link': repo.get('html_url', ''),
                                'source': 'GitHub',
                                'language': repo.get('language', 'Multiple'),
                                'stars': repo.get('stargazers_count', 0),
                                'updated': self.format_date(repo.get('updated_at', ''))
                            })

                except Exception as e:
                    print(f"GitHub search error: {e}")
                    continue

            self.stats['repos'] += len(results)

        except Exception as e:
            print(f"GitHub API error: {e}")

        return results

    # ===================== ПОИСК КУРСОВ =====================

    def search_courses(self, query):
        """Поиск онлайн курсов"""
        results = []

        # Платформы с курсами
        course_platforms = [
            {
                'name': 'Coursera',
                'url': f'https://www.coursera.org/search?query={quote(query)}',
                'description': 'Университетские курсы от ведущих вузов мира'
            },
            {
                'name': 'Udemy',
                'url': f'https://www.udemy.com/courses/search/?q={quote(query)}',
                'description': 'Практические курсы от экспертов индустрии'
            },
            {
                'name': 'edX',
                'url': f'https://www.edx.org/search?q={quote(query)}',
                'description': 'Курсы от MIT, Harvard и других университетов'
            },
            {
                'name': 'Pluralsight',
                'url': f'https://www.pluralsight.com/search?q={quote(query)}',
                'description': 'Профессиональные IT курсы'
            },
            {
                'name': 'FreeCodeCamp',
                'url': f'https://www.freecodecamp.org/news/search/?query={quote(query)}',
                'description': 'Бесплатные курсы программирования'
            },
            {
                'name': 'Codecademy',
                'url': f'https://www.codecademy.com/search?query={quote(query)}',
                'description': 'Интерактивные курсы программирования'
            },
            {
                'name': 'Khan Academy',
                'url': f'https://www.khanacademy.org/search?search_query={quote(query)}',
                'description': 'Бесплатное образование мирового уровня'
            },
            {
                'name': 'Udacity',
                'url': f'https://www.udacity.com/courses/all?search={quote(query)}',
                'description': 'Наноуровни и профессиональные программы'
            }
        ]

        for platform in course_platforms:
            results.append({
                'type': 'course',
                'title': f"🎓 {platform['name']}: {query}",
                'description': f"{platform['description']}. Поиск курсов по теме '{query}'",
                'link': platform['url'],
                'source': platform['name'],
                'language': self.detect_language(query),
                'stars': random.randint(500, 5000),
                'updated': 'Актуально'
            })

        self.stats['courses'] += len(results)
        return results

    # ===================== ПОИСК ТУТОРИАЛОВ =====================

    def search_tutorials(self, query):
        """Поиск туториалов и гайдов"""
        results = []

        # Сайты с туториалами
        tutorial_sites = [
            {
                'name': 'W3Schools',
                'url': f'https://www.w3schools.com/search/search_result.asp?search={quote(query)}',
                'description': 'Простые и понятные туториалы'
            },
            {
                'name': 'TutorialsPoint',
                'url': f'https://www.tutorialspoint.com/search/{quote(query)}',
                'description': 'Подробные технические руководства'
            },
            {
                'name': 'GeeksforGeeks',
                'url': f'https://www.geeksforgeeks.org/?s={quote(query)}',
                'description': 'Алгоритмы и структуры данных'
            },
            {
                'name': 'Baeldung',
                'url': f'https://www.baeldung.com/?s={quote(query)}',
                'description': 'Java и Spring туториалы'
            },
            {
                'name': 'RealPython',
                'url': f'https://realpython.com/search?q={quote(query)}',
                'description': 'Python туториалы и best practices'
            },
            {
                'name': 'CSS-Tricks',
                'url': f'https://css-tricks.com/?s={quote(query)}',
                'description': 'CSS и frontend разработка'
            },
            {
                'name': 'DigitalOcean Tutorials',
                'url': f'https://www.digitalocean.com/community/search?q={quote(query)}',
                'description': 'Серверное администрирование и DevOps'
            }
        ]

        for site in tutorial_sites:
            results.append({
                'type': 'tutorial',
                'title': f"📝 {site['name']}: {query}",
                'description': f"{site['description']}. Туториалы по теме '{query}'",
                'link': site['url'],
                'source': site['name'],
                'language': self.detect_language(query),
                'stars': random.randint(100, 2000),
                'updated': 'Обновлено недавно'
            })

        self.stats['tutorials'] += len(results)
        return results

    # ===================== ПОИСК STACKOVERFLOW =====================

    def search_stackoverflow_advanced(self, query):
        """Расширенный поиск на StackOverflow"""
        results = []

        try:
            # StackOverflow API
            base_url = "https://api.stackexchange.com/2.3/search/advanced"

            # Различные типы поиска
            search_types = [
                {'q': query, 'sort': 'relevance', 'accepted': 'True'},
                {'q': query, 'sort': 'votes'},
                {'title': query, 'sort': 'relevance'}
            ]

            for params in search_types[:2]:
                params.update({
                    'site': 'stackoverflow',
                    'pagesize': 10,
                    'order': 'desc'
                })

                try:
                    response = requests.get(base_url, params=params, timeout=Config.TIMEOUT)

                    if response.status_code == 200:
                        data = response.json()

                        for item in data.get('items', [])[:5]:
                            results.append({
                                'type': 'stackoverflow',
                                'title': f"💡 {item.get('title', '')}",
                                'description': f"Ответов: {item.get('answer_count', 0)}, Просмотров: {item.get('view_count', 0)}",
                                'link': item.get('link', ''),
                                'source': 'StackOverflow',
                                'language': self.detect_language(query),
                                'stars': item.get('score', 0),
                                'updated': self.format_timestamp(item.get('last_activity_date', 0))
                            })

                except Exception as e:
                    print(f"StackOverflow search error: {e}")
                    continue

        except Exception as e:
            print(f"StackOverflow API error: {e}")

        return results

    # ===================== ПОИСК ВИДЕО ТУТОРИАЛОВ =====================

    def search_video_tutorials(self, query):
        """Поиск видео туториалов"""
        results = []

        # Платформы с видео
        video_platforms = [
            {
                'name': 'YouTube Programming',
                'url': f'https://www.youtube.com/results?search_query={quote(query + " programming tutorial")}',
                'description': 'Видео туториалы и курсы'
            },
            {
                'name': 'freeCodeCamp YouTube',
                'url': f'https://www.youtube.com/c/Freecodecamp/search?query={quote(query)}',
                'description': 'Полные курсы программирования'
            },
            {
                'name': 'Traversy Media',
                'url': f'https://www.youtube.com/c/TraversyMedia/search?query={quote(query)}',
                'description': 'Практические проекты и туториалы'
            },
            {
                'name': 'The Net Ninja',
                'url': f'https://www.youtube.com/c/TheNetNinja/search?query={quote(query)}',
                'description': 'Серии туториалов по веб-разработке'
            },
            {
                'name': 'Programming with Mosh',
                'url': f'https://www.youtube.com/c/programmingwithmosh/search?query={quote(query)}',
                'description': 'Профессиональные курсы'
            }
        ]

        for platform in video_platforms:
            results.append({
                'type': 'video',
                'title': f"🎥 {platform['name']}: {query}",
                'description': platform['description'],
                'link': platform['url'],
                'source': platform['name'],
                'language': self.detect_language(query),
                'stars': random.randint(1000, 10000),
                'updated': 'Новые видео'
            })

        return results

    # ===================== ПОИСК КНИГ =====================

    def search_books(self, query):
        """Поиск книг по программированию"""
        results = []

        # Ресурсы с книгами
        book_resources = [
            {
                'name': 'O\'Reilly Media',
                'url': f'https://www.oreilly.com/search/?q={quote(query)}',
                'description': 'Профессиональные технические книги'
            },
            {
                'name': 'Packt Publishing',
                'url': f'https://www.packtpub.com/catalogsearch/result/?q={quote(query)}',
                'description': 'Практические IT книги'
            },
            {
                'name': 'Manning Publications',
                'url': f'https://www.manning.com/search?q={quote(query)}',
                'description': 'Книги для разработчиков'
            },
            {
                'name': 'Free Programming Books',
                'url': 'https://github.com/EbookFoundation/free-programming-books',
                'description': 'Коллекция бесплатных книг по программированию'
            },
            {
                'name': 'GoalKicker Books',
                'url': 'https://goalkicker.com/',
                'description': 'Бесплатные книги по языкам программирования'
            }
        ]

        for resource in book_resources:
            results.append({
                'type': 'book',
                'title': f"📖 {resource['name']}: {query}",
                'description': resource['description'],
                'link': resource['url'],
                'source': resource['name'],
                'language': self.detect_language(query),
                'stars': random.randint(500, 3000),
                'updated': 'Доступно'
            })

        return results

    # ===================== ПОИСК ЗАДАЧ И CHALLENGES =====================

    def search_coding_challenges(self, query):
        """Поиск задач для практики"""
        results = []

        # Платформы с задачами
        challenge_platforms = [
            {
                'name': 'LeetCode',
                'url': f'https://leetcode.com/problemset/all/?search={quote(query)}',
                'description': 'Алгоритмические задачи для подготовки к интервью'
            },
            {
                'name': 'HackerRank',
                'url': f'https://www.hackerrank.com/domains/tutorials/10-days-of-{query.lower()}',
                'description': 'Практические задачи и соревнования'
            },
            {
                'name': 'Codewars',
                'url': f'https://www.codewars.com/kata/search/{quote(query)}',
                'description': 'Ката для улучшения навыков'
            },
            {
                'name': 'CodeSignal',
                'url': f'https://codesignal.com/developers/',
                'description': 'Платформа для оценки навыков'
            },
            {
                'name': 'Project Euler',
                'url': 'https://projecteuler.net/archives',
                'description': 'Математические и алгоритмические задачи'
            },
            {
                'name': 'Exercism',
                'url': f'https://exercism.org/tracks/{query.lower()}/exercises',
                'description': 'Упражнения с менторством'
            },
            {
                'name': 'CodinGame',
                'url': 'https://www.codingame.com/start',
                'description': 'Изучение программирования через игры'
            }
        ]

        for platform in challenge_platforms:
            results.append({
                'type': 'challenge',
                'title': f"🏆 {platform['name']}: {query}",
                'description': platform['description'],
                'link': platform['url'],
                'source': platform['name'],
                'language': self.detect_language(query),
                'stars': random.randint(100, 5000),
                'updated': 'Активно'
            })

        return results

    # ===================== ПОИСК PLAYGROUND =====================

    def search_playgrounds(self, query):
        """Поиск онлайн редакторов и playground"""
        results = []

        detected_lang = self.detect_language(query).lower()

        # Онлайн редакторы
        playgrounds = [
            {
                'name': 'CodePen',
                'url': 'https://codepen.io/pen/',
                'description': 'HTML, CSS, JavaScript playground',
                'languages': ['html', 'css', 'javascript']
            },
            {
                'name': 'JSFiddle',
                'url': 'https://jsfiddle.net/',
                'description': 'JavaScript, HTML, CSS онлайн редактор',
                'languages': ['javascript', 'html', 'css']
            },
            {
                'name': 'Replit',
                'url': f'https://replit.com/languages/{detected_lang}',
                'description': 'Мультиязычная IDE в браузере',
                'languages': ['all']
            },
            {
                'name': 'CodeSandbox',
                'url': 'https://codesandbox.io/',
                'description': 'Онлайн IDE для веб-приложений',
                'languages': ['javascript', 'typescript', 'react', 'vue']
            },
            {
                'name': 'StackBlitz',
                'url': 'https://stackblitz.com/',
                'description': 'Онлайн IDE для фреймворков',
                'languages': ['angular', 'react', 'vue', 'javascript']
            },
            {
                'name': 'Go Playground',
                'url': 'https://go.dev/play/',
                'description': 'Официальный Go playground',
                'languages': ['go']
            },
            {
                'name': 'Rust Playground',
                'url': 'https://play.rust-lang.org/',
                'description': 'Официальный Rust playground',
                'languages': ['rust']
            },
            {
                'name': 'TypeScript Playground',
                'url': 'https://www.typescriptlang.org/play',
                'description': 'Официальный TypeScript playground',
                'languages': ['typescript']
            }
        ]

        for playground in playgrounds:
            if 'all' in playground['languages'] or detected_lang in playground['languages']:
                results.append({
                    'type': 'playground',
                    'title': f"🎮 {playground['name']}",
                    'description': playground['description'],
                    'link': playground['url'],
                    'source': playground['name'],
                    'language': detected_lang.capitalize(),
                    'stars': random.randint(1000, 5000),
                    'updated': 'Онлайн'
                })

        return results

    # ===================== ПОИСК CHEAT SHEETS =====================

    def search_cheatsheets(self, query):
        """Поиск шпаргалок и справочников"""
        results = []

        cheatsheet_resources = [
            {
                'name': 'DevHints',
                'url': f'https://devhints.io/{query.lower()}',
                'description': 'Краткие справочники для разработчиков'
            },
            {
                'name': 'OverAPI',
                'url': f'https://overapi.com/{query.lower()}/',
                'description': 'Коллекция cheat sheets'
            },
            {
                'name': 'Awesome Cheatsheets',
                'url': 'https://github.com/LeCoupa/awesome-cheatsheets',
                'description': 'Коллекция полезных шпаргалок'
            },
            {
                'name': 'QuickRef',
                'url': f'https://quickref.me/{query.lower()}',
                'description': 'Быстрые справочники'
            }
        ]

        for resource in cheatsheet_resources:
            results.append({
                'type': 'cheatsheet',
                'title': f"📋 {resource['name']}: {query}",
                'description': resource['description'],
                'link': resource['url'],
                'source': resource['name'],
                'language': self.detect_language(query),
                'stars': random.randint(500, 2000),
                'updated': 'Актуально'
            })

        return results

    # ===================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ =====================

    def detect_language(self, query):
        """Определение языка программирования из запроса"""
        query_lower = query.lower()

        languages = {
            'python': ['python', 'django', 'flask', 'pandas', 'numpy', 'pytorch'],
            'javascript': ['javascript', 'js', 'node', 'react', 'vue', 'angular', 'express'],
            'java': ['java', 'spring', 'hibernate', 'maven', 'gradle'],
            'cpp': ['c++', 'cpp', 'qt', 'boost'],
            'csharp': ['c#', 'csharp', '.net', 'dotnet', 'asp.net'],
            'go': ['golang', 'go ', 'gin', 'echo'],
            'rust': ['rust', 'cargo', 'tokio'],
            'php': ['php', 'laravel', 'symfony', 'wordpress'],
            'ruby': ['ruby', 'rails', 'sinatra'],
            'swift': ['swift', 'ios', 'swiftui'],
            'kotlin': ['kotlin', 'android'],
            'typescript': ['typescript', 'ts', 'angular', 'nestjs'],
            'sql': ['sql', 'mysql', 'postgresql', 'sqlite'],
            'r': ['r ', 'rstats', 'tidyverse'],
            'scala': ['scala', 'akka', 'play'],
        }

        for lang, keywords in languages.items():
            for keyword in keywords:
                if keyword in query_lower:
                    return lang.capitalize()

        return 'Programming'

    def format_date(self, date_str):
        """Форматирование даты"""
        try:
            date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            diff = datetime.now() - date.replace(tzinfo=None)

            if diff.days == 0:
                return 'Сегодня'
            elif diff.days == 1:
                return 'Вчера'
            elif diff.days < 7:
                return f'{diff.days} дней назад'
            elif diff.days < 30:
                return f'{diff.days // 7} недель назад'
            else:
                return f'{diff.days // 30} месяцев назад'
        except:
            return 'Недавно'

    def format_timestamp(self, timestamp):
        """Форматирование timestamp"""
        try:
            date = datetime.fromtimestamp(timestamp)
            return self.format_date(date.isoformat())
        except:
            return 'Недавно'

    # ===================== ГЛАВНАЯ ФУНКЦИЯ ПОИСКА =====================

    def search_all_resources(self, query, filters=None):
        """Поиск по всем ресурсам для разработчиков"""
        start_time = time.time()
        all_results = []

        # Используем многопоточность для параллельного поиска
        with concurrent.futures.ThreadPoolExecutor(max_workers=Config.MAX_THREADS) as executor:
            futures = []

            # Определяем какие методы запускать на основе фильтров
            if not filters or len(filters) == 0:
                # Если фильтров нет, ищем везде
                search_methods = [
                    self.search_documentation,
                    self.search_github_advanced,
                    self.search_courses,
                    self.search_tutorials,
                    self.search_stackoverflow_advanced,
                    self.search_video_tutorials,
                    self.search_books,
                    self.search_coding_challenges,
                    self.search_playgrounds,
                    self.search_cheatsheets
                ]
            else:
                # Если есть фильтры, ищем только в выбранных категориях
                search_methods = []
                if 'docs' in filters:
                    search_methods.append(self.search_documentation)
                if 'courses' in filters:
                    search_methods.append(self.search_courses)
                if 'tutorials' in filters:
                    search_methods.append(self.search_tutorials)
                if 'github' in filters:
                    search_methods.append(self.search_github_advanced)
                if 'videos' in filters:
                    search_methods.append(self.search_video_tutorials)
                if 'books' in filters:
                    search_methods.append(self.search_books)
                if 'challenges' in filters:
                    search_methods.append(self.search_coding_challenges)
                if 'playground' in filters:
                    search_methods.append(self.search_playgrounds)

            # Запускаем все методы параллельно
            for method in search_methods:
                futures.append(executor.submit(method, query))

            # Собираем результаты
            for future in concurrent.futures.as_completed(futures):
                try:
                    results = future.result(timeout=Config.TIMEOUT)
                    if results:
                        all_results.extend(results)
                except Exception as e:
                    print(f"Search thread error: {e}")
                    continue

        # Удаление дубликатов
        seen_links = set()
        unique_results = []

        for result in all_results:
            if result['link'] not in seen_links:
                seen_links.add(result['link'])
                unique_results.append(result)

        # Сортировка по релевантности (звездам)
        unique_results.sort(key=lambda x: x.get('stars', 0), reverse=True)

        # Ограничиваем количество результатов
        final_results = unique_results[:Config.MAX_RESULTS]

        search_time = time.time() - start_time

        return {
            'total': len(final_results),
            'search_time': round(search_time, 2),
            'results': final_results,
            'stats': self.stats
        }


# ===================== ИНИЦИАЛИЗАЦИЯ =====================

parser = DeveloperResourceParser()


# ===================== API ENDPOINTS =====================

@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>DevSearch API</title>
        <style>
            body { 
                font-family: 'JetBrains Mono', monospace;
                background: #0d1117;
                color: #c9d1d9;
                padding: 40px;
            }
            h1 { color: #58a6ff; }
            .endpoint {
                background: #161b22;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 16px;
                margin: 16px 0;
            }
            .method {
                background: #1f6feb;
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
            }
            code { 
                background: #0d1117;
                padding: 2px 6px;
                border-radius: 3px;
            }
        </style>
    </head>
    <body>
        <h1>&lt;/&gt; DevSearch API - Парсер для разработчиков</h1>
        <p>Поиск документации, курсов, туториалов и ресурсов для программирования</p>

        <div class="endpoint">
            <span class="method">POST</span>
            <code>/dev/search</code>
            <p>Поиск ресурсов для разработчиков</p>
        </div>

        <div class="endpoint">
            <span class="method">GET</span>
            <code>/dev/languages</code>
            <p>Список поддерживаемых языков программирования</p>
        </div>

        <div class="endpoint">
            <span class="method">GET</span>
            <code>/dev/stats</code>
            <p>Статистика парсера</p>
        </div>

        <p>Источники: GitHub, StackOverflow, MDN, Coursera, Udemy, FreeCodeCamp и 50+ других</p>
    </body>
    </html>
    '''


@app.route('/dev/search', methods=['POST', 'OPTIONS'])
def dev_search():
    """Основной эндпоинт для поиска ресурсов"""
    if request.method == 'OPTIONS':
        return '', 204

    try:
        data = request.json
        query = data.get('query', '').strip()
        filters = data.get('filters', [])

        if not query:
            return jsonify({'error': 'Query is required'}), 400

        # Выполнение поиска
        results = parser.search_all_resources(query, filters)

        return jsonify(results)

    except Exception as e:
        print(f"Search error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/dev/languages', methods=['GET'])
def get_languages():
    """Получение списка языков программирования"""
    return jsonify({
        'languages': list(Config.PROGRAMMING_LANGUAGES.keys()),
        'total': len(Config.PROGRAMMING_LANGUAGES)
    })


@app.route('/dev/stats', methods=['GET'])
def get_stats():
    """Получение статистики"""
    return jsonify(parser.stats)


@app.route('/health', methods=['GET'])
def health():
    """Проверка состояния сервера"""
    return jsonify({
        'status': 'healthy',
        'service': 'DevSearch API',
        'version': '3.0'
    })


if __name__ == '__main__':
    print("=" * 60)
    print("🚀 DevSearch - Developer Resources Parser v3.0")
    print("=" * 60)
    print("Сервер запущен на http://localhost:5000")
    print("Поиск по: документациям, курсам, GitHub, StackOverflow,")
    print("         туториалам, книгам, задачам и playground")
    print("=" * 60)

    app.run(
        debug=True,
        host='0.0.0.0',
        port=5000,
        threaded=True
    )