from django.apps import AppConfig

class FixturesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'fixtures'
    
    def ready(self):
        # Импортируем команды при готовности приложения
        from .management.commands.create_test_data import Command
