from django.db import migrations


STUDENTS = [
    ("Mira Desai", "CS-2401", "B.Sc. CS · Year 1"),
    ("Arjun Mehta", "CS-2402", "B.Sc. CS · Year 1"),
    ("Nisha Rao", "CS-2403", "B.Sc. CS · Year 1"),
    ("Kabir Shah", "CS-2404", "B.Sc. CS · Year 1"),
    ("Anaya Sen", "CS-2405", "B.Sc. CS · Year 1"),
    ("Ishan Malik", "CS-2501", "B.Sc. CS · Year 2"),
    ("Tara Menon", "CS-2502", "B.Sc. CS · Year 2"),
    ("Dev Patel", "CS-2503", "B.Sc. CS · Year 2"),
    ("Leena Kapoor", "CS-2504", "B.Sc. CS · Year 2"),
    ("Rohan Iyer", "CS-2505", "B.Sc. CS · Year 2"),
]
SUBJECTS = ["Database Systems", "Discrete Mathematics", "Python Programming"]


def seed_sample_roster(apps, schema_editor):
    database = schema_editor.connection.alias
    student_model = apps.get_model("attendance", "Student")
    subject_model = apps.get_model("attendance", "Subject")

    for name, roll_number, class_name in STUDENTS:
        student_model.objects.using(database).get_or_create(
            roll_number=roll_number,
            class_name=class_name,
            defaults={"name": name},
        )
    for name in SUBJECTS:
        subject_model.objects.using(database).get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("attendance", "0001_initial")]

    operations = [migrations.RunPython(seed_sample_roster, migrations.RunPython.noop)]
