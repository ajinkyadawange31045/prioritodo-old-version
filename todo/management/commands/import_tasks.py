from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
import openpyxl
from todo.models import Task, Tag


class Command(BaseCommand):
    help = 'Import tasks from Excel file'

    def add_arguments(self, parser):
        parser.add_argument('file', type=str, help='Excel file path')
        parser.add_argument('--user', type=str, required=True, help='Username to import tasks for')

    def handle(self, *args, **options):
        file_path = options.get('file')
        username = options.get('user')

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User "{username}" not found'))
            return

        try:
            workbook = openpyxl.load_workbook(file_path)
            ws = workbook.active

            created_count = 0
            errors = []

            for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                try:
                    title, quadrant, description, due_date, due_time, repeat, reminder, completed, tags_str = row[:9]

                    if not title:
                        continue

                    # Map quadrant display name to code
                    quadrant_map = {
                        'Important & Urgent': 'IU',
                        'Important & Not Urgent': 'IN',
                        'Urgent & Not Important': 'UI',
                        'Not Important Nor Urgent': 'NN',
                        'IU': 'IU',
                        'IN': 'IN',
                        'UI': 'UI',
                        'NN': 'NN',
                    }
                    quadrant_code = quadrant_map.get(quadrant, 'NN')

                    # Parse completed
                    is_completed = completed in [True, 'Yes', 'yes', 'TRUE', 'true', 1]

                    task = Task.objects.create(
                        user=user,
                        title=title,
                        quadrant=quadrant_code,
                        description=description or '',
                        due_date=due_date,
                        due_time=due_time,
                        repeat=repeat or 'none',
                        reminder=reminder,
                        completed=is_completed
                    )

                    # Add tags
                    if tags_str:
                        tag_names = [t.strip() for t in tags_str.split(',')]
                        for tag_name in tag_names:
                            if tag_name:
                                tag, _ = Tag.objects.get_or_create(
                                    user=user,
                                    name=tag_name,
                                    defaults={'color': '#4ECDC4'}
                                )
                                task.tags.add(tag)

                    created_count += 1
                except Exception as e:
                    errors.append(f'Row {row_idx}: {str(e)}')

            self.stdout.write(self.style.SUCCESS(f'Successfully imported {created_count} tasks'))
            if errors:
                self.stdout.write(self.style.WARNING(f'Errors: {len(errors)}'))
                for error in errors:
                    self.stdout.write(f'  {error}')

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f'File "{file_path}" not found'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
