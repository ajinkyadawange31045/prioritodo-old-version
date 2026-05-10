from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from todo.models import Task, Tag


class Command(BaseCommand):
    help = 'Export tasks to Excel file'

    def add_arguments(self, parser):
        parser.add_argument('--user', type=str, help='Username to export tasks for')
        parser.add_argument('--output', type=str, default='tasks_export.xlsx', help='Output file path')

    def handle(self, *args, **options):
        username = options.get('user')
        output_file = options.get('output')

        if username:
            try:
                user = User.objects.get(username=username)
                tasks = Task.objects.filter(user=user)
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'User "{username}" not found'))
                return
        else:
            tasks = Task.objects.all()

        # Create workbook
        workbook = openpyxl.Workbook()
        ws = workbook.active
        ws.title = 'Tasks'

        # Headers
        headers = ['Title', 'Quadrant', 'Description', 'Due Date', 'Due Time', 'Repeat', 'Reminder', 'Completed', 'Tags']
        ws.append(headers)

        # Style headers
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF')
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')

        # Add data
        for task in tasks:
            tags = ', '.join([tag.name for tag in task.tags.all()])
            ws.append([
                task.title,
                task.get_quadrant_display(),
                task.description,
                task.due_date,
                task.due_time,
                task.repeat,
                task.reminder,
                'Yes' if task.completed else 'No',
                tags
            ])

        # Adjust column widths
        ws.column_dimensions['A'].width = 30
        ws.column_dimensions['B'].width = 25
        ws.column_dimensions['C'].width = 30
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 12
        ws.column_dimensions['G'].width = 12
        ws.column_dimensions['H'].width = 12
        ws.column_dimensions['I'].width = 20

        # Save
        workbook.save(output_file)
        self.stdout.write(self.style.SUCCESS(f'Successfully exported {tasks.count()} tasks to {output_file}'))
