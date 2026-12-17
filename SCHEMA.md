# Схема данных (schema.sql)

## Связи
- programs.direction_id → directions.id
- programs.age_group_id → age_groups.id
- programs.teacher_id → teachers.id
- programs.submitted_by → users.id (автор)
- programs.reviewed_by → users.id (методист, что принял/вернул)
- modules.program_id → programs.id
- groups.program_id → programs.id
- teachers.direction_id → directions.id