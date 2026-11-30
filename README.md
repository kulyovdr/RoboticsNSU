# Robotics workspace — PR04

Практическая работа PR04: параметризуем движение ноды `patrol` — параметры
`linear_speed`, `turn_rate`, `publish_hz` управляют командой Twist и таймером;
проверка допустимости значения до изменения активного состояния; отказ
воспроизведён дефектным коммитом и доказан его откатом.
Окружение: Ubuntu 26.04, ROS 2 Lyrical, RMW `rmw_fastrtps_cpp`.

## Требования

- ROS 2 Lyrical с `rclpy`, `geometry_msgs`, `rcl_interfaces`, `turtlesim_msgs`, `turtlesim`, `colcon`;
- пакет `turtle_bringup` из PR02 для запуска симулятора;
- терминалы: T (сборка), A (симулятор), B (нода), C (наблюдение);
- в snap-сессии VS Code turtlesim требует снятия snap-переменных GUI — команды в `evidence/pr04/parameters.md`.

## Сборка

```bash
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install --packages-select patrol
source install/setup.bash
ros2 pkg prefix patrol
```

## Запуск

В каждом терминале: `source /opt/ros/lyrical/setup.bash; source install/setup.bash;
export ROS_DOMAIN_ID=128`.

```bash
# A — симулятор
ros2 launch turtle_bringup sim.launch.py
# B — нода с remap: издатель cmd_vel соединяется с /turtle1/cmd_vel
ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
# C — наблюдение
ros2 node list --no-daemon --spin-time 2
timeout 10 ros2 topic hz /turtle1/cmd_vel
```

## Параметры ноды

| параметр | по умолчанию | допустимо |
|---|---|---|
| `linear_speed` | 0.5 м/с | 0–1 |
| `turn_rate` | 0.3 рад/с | −1–1 |
| `publish_hz` | 10.0 Гц | 1–30 |

Только конечные числа. Проверка выполняется в колбэке `add_on_set_parameters_callback`
до любых изменений состояния: при `successful=False` значение не сохраняется,
таймер и поток команд не трогаются. При принятой смене частоты пост-колбэк
`apply` отменяет прежний таймер и создаёт новый с периодом `1/publish_hz` —
активным остаётся ровно один таймер.

```bash
ros2 param set /patrol publish_hz 5.0   # поток станет ~5 Гц (мин. интервал 0.200 с)
ros2 param set /patrol publish_hz 0.0   # Setting parameter failed: publish_hz must be finite and in [1.0, 30.0]
ros2 param get /patrol publish_hz       # прежнее значение
```

Дефект (отключённая проверка) и доказательство отката — в
`evidence/pr04/parameters.md`: дефектный коммит `264af82` и его откат
коммитом реализации.

## Поведение ноды

Подписка на `/turtle1/pose` сохраняет последнюю позу (callback только сохраняет);
таймер публикует Twist: до первой позы — нулевой, после — `linear.x=linear_speed`,
`angular.z=turn_rate`. Выбор команды — чистая функция `choose_cmd(pose,
linear_speed, turn_rate)`, проверка значений — чистые `valid_param` /
`validate_values`; обе покрыты pytest вместе с поведением ноды.

## Evidence и CI

`evidence/pr04/`: `parameters.md`, `tests.txt`, `report.json`.
CI job `pr04-build`: сборка patrol, pytest и `check_practice.py PR04` (kit w10).
Локально:

```bash
python3 -m pytest src/patrol/test
python3 .course-kit/v1/tools/check_practice.py PR04 --submission .
```
