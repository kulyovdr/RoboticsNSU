# Рабочая область ROS 2 — ПР06

ПР06 посвящена параметризованной модели робота с рулевым управлением Аккермана
в URDF/Xacro. Узел `robot_state_publisher` публикует дерево систем координат,
RViz показывает модель, а отдельная проверка демонстрирует QoS топика
`/tf_static`. Размеры взяты из `.course-kit/v1/models/course_ackermann/model.sdf`.
Единицы измерения — метры и килограммы, оси соответствуют REP-103: X вперёд,
Y влево, Z вверх.

## Сборка

```bash
source /opt/ros/lyrical/setup.bash
cd /home/danil/robotics_ws
colcon build --symlink-install --packages-select course_description
source install/setup.bash
xacro src/course_description/urdf/vehicle.urdf.xacro > /tmp/vehicle.urdf
check_urdf /tmp/vehicle.urdf
```

Переменные Xacro `wheel_base`, `wheel_track` и `wheel_radius` задают базу,
колею и радиус колёс. Визуальное описание (`visual`) и описание столкновений
(`collision`) корпуса и колёс заданы отдельно. Камера, лидар и IMU имеют
фиксированные дочерние системы координат относительно `base_link`.
`camera_optical_frame` задаёт стандартную оптическую ориентацию камеры.

## Запуск модели

```bash
source /opt/ros/lyrical/setup.bash
cd /home/danil/robotics_ws
source install/setup.bash
ros2 launch course_description display.launch.py
```

Файл запуска включает `robot_state_publisher` с развёрнутым Xacro и RViz, где
неподвижная система отсчёта задана как `base_link`. При первом старте RViz
может сообщить, что ещё не создан пользовательский файл
`~/.rviz2/persistent_settings`; его отсутствие не мешает загрузке модели.
Сообщение RViz о недоступном стереорежиме носит информационный характер и не
означает ошибку загрузки модели.

Проверки дерева:

```bash
ros2 run tf2_ros tf2_echo base_link lidar_link
ros2 run tf2_tools view_frames --wait-time 1.0 --output /tmp/pr06_frames
```

Для подвижных колёс нужен источник `joint_states`. Пример публикует актуальную
временную метку, чтобы `robot_state_publisher` сформировал динамический `/tf`:

```bash
ros2 topic pub -r 10 /joint_states sensor_msgs/msg/JointState \
  "{header: auto, name: [front_left_wheel_joint], position: [0.0]}"
```

Остановите издатель через `Ctrl+C`, когда проверка завершена. Без `joint_states`
системы координат колёс не появятся в динамическом `/tf`; фиксированные системы
координат датчиков доступны сразу через `/tf_static`.

## Проверка QoS

Пока работает `display.launch.py`, сохраните профиль издателя и результат двух
подписок, запущенных после публикации фиксированных преобразований:

```bash
mkdir -p evidence/pr06
{
  echo '## Сведения о топике /tf_static'
  ros2 topic info /tf_static --verbose
  echo '## Поздняя подписка transient_local'
  timeout 4 ros2 topic echo /tf_static --once \
    --qos-durability transient_local --qos-reliability reliable
  echo "transient_local exit=$?"
  echo '## Поздняя подписка volatile'
  timeout 4 ros2 topic echo /tf_static --once \
    --qos-durability volatile --qos-reliability reliable
  echo "volatile exit=$?"
} > evidence/pr06/tf-qos.txt 2>&1
```

Ожидается издатель `/tf_static` с `RELIABLE` и `TRANSIENT_LOCAL`: поздний
подписчик `transient_local` получает сохранённые преобразования (код 0), а
`volatile` — нет (код 124). `/tf` предназначен для меняющихся преобразований и
использует `VOLATILE`; новый подписчик получает только следующие сообщения.

## Проверка ошибки родителя

Ожидаемая связь `lidar_joint` — `base_link` → `lidar_link` со смещением
`(0.28, 0, 0.38)`. Для воспроизведения ошибки временно замените родителя
`lidar_joint` на `camera_link`, сохранив смещение. URDF останется синтаксически
допустимым, но `tf2_echo base_link lidar_link` покажет `(0.56, 0, 0.76)`, а
структурный тест завершится ошибкой. Верните `base_link`; тест и ожидаемое
смещение должны восстановиться. Инструкция курса требует показывать дефект в
отдельной ветке или коммите. В проверке до первого коммита изменение временно
вносилось и затем отменялось; отдельная ветка или коммит не создавались.

## Тесты и подтверждения

```bash
colcon test --packages-select course_description
colcon test-result --verbose
python3 .course-kit/v1/tools/check_practice.py PR06 --submission .
```

В `evidence/pr06/` находятся `frames.md`, `model-check.txt`, `tf-qos.txt` и
`report.json`. Остальные каталоги `evidence/` сохранены. Для окончательной
автопроверки в поле `commit` отчёта после первого коммита реализации нужно
указать его полный SHA.
