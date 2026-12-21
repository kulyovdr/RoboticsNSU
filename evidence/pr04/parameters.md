# PR04 — параметры patrol: реальные команды и вывод

Окружение: ROS 2 Lyrical, `ROS_DOMAIN_ID=128`. Сборка:
`colcon build --symlink-install --packages-select patrol`.

Запуск. В сессии VS Code (snap) turtlesim падает на старте GUI: переменные
`GTK_PATH`, `GIO_MODULE_DIR`, `GSETTINGS_SCHEMA_DIR` и GDK-кэш указывают на
библиотеки snap core20, несовместимые с системным glibc
(`GLib-GIO-ERROR` / `undefined symbol: __libc_pthread_init`). Поэтому turtlesim
запускается с снятыми snap-переменными:

```bash
# терминал 1
env -u GTK_PATH -u GTK_MODULES -u GIO_MODULE_DIR -u GDK_PIXBUF_MODULEDIR \
    -u GDK_PIXBUF_MODULE_FILE -u GTK_IM_MODULE_FILE QT_QPA_PLATFORM=xcb \
    ros2 run turtlesim turtlesim_node
# терминал 2 (ремэп из ПР03)
ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
```

## 1. База

```
$ ros2 param list /patrol
linear_speed
publish_hz
start_type_description_service
turn_rate
use_sim_time

$ ros2 param get /patrol publish_hz
Double value is: 10.0

$ timeout 6 ros2 topic hz /turtle1/cmd_vel
average rate: 10.011
	min: 0.098s max: 0.103s std dev: 0.00134s window: 9
average rate: 10.005
```

## 2. Дефект (коммит 264af82 «PR04: временный дефект — проверка publish_hz отключена»)

В `validate` вместо проверки — `return SetParametersResult(successful=True)`.

```
$ ros2 param set /patrol publish_hz 0.0
!rclpy.ok()
cli rc=124        # ответа нет: нода умирает, обрабатывая запрос
```

Лог процесса patrol:

```
Traceback (most recent call last):
  ...
  File "/opt/ros/lyrical/lib/python3.14/site-packages/rclpy/parameter_service.py", line 142, in _set_parameters_callback
    result = node.set_parameters_atomically([param])
  ...
  File "/opt/ros/lyrical/lib/python3.14/site-packages/rclpy/node.py", line 944, in _set_parameters_atomically_common
    self._call_post_set_parameters_callback(parameter_list)
  ...
  File "/home/danil/robotics_ws/build/patrol/patrol/patrol.py", line 84, in apply
    1.0 / self.publish_hz, self.timer_callback)
    ~~~~^~~~~~~~~~~~~~~~~
ZeroDivisionError: division by zero
[ros2run]: Process exited with failure 1
```

Состояние после:

```
$ ros2 node list --no-daemon --spin-time 2
/turtlesim                      # /patrol исчез

$ timeout 5 ros2 topic hz /turtle1/cmd_vel
WARNING: topic [/turtle1/cmd_vel] does not appear to be published yet
```

Отказ воспроизводится стабильно: тот же коммит, та же команда, тот же итог.
Старый таймер к моменту исключения уже отменён (`apply` отменяет до вычисления
периода), поэтому активное состояние разрушено безвозвратно.

## 3. Проверка возвращена (коммит 8d714f0238d091da9c69e4d0cc47da69c7989acd)

Тот же опыт на исправленной ноде:

```
$ ros2 param set /patrol publish_hz 0.0
Setting parameter failed: publish_hz must be finite and in [1.0, 30.0]

$ ros2 param get /patrol publish_hz
Double value is: 10.0           # старое значение сохранено

$ ros2 node list --no-daemon --spin-time 1
/patrol
/turtlesim                      # обе ноды живы

$ timeout 6 ros2 topic hz /turtle1/cmd_vel
average rate: 10.004
	min: 0.099s max: 0.101s std dev: 0.00065s window: 9
                                # поток не изменился
```

## 4. Допустимое значение меняет поток (10 → 5 Гц)

```
$ ros2 param set /patrol publish_hz 5.0
Set parameter successful

$ ros2 param get /patrol publish_hz
Double value is: 5.0

$ timeout 6 ros2 topic hz /turtle1/cmd_vel
average rate: 5.003
	min: 0.200s max: 0.200s std dev: 0.00030s window: 4
```

Период ровно 0.200 с — таймер пересоздан (`timer.cancel()` + `create_timer`),
активным остаётся один таймер (иначе было бы 10+5=15 Гц).

## 5. Отрицательное значение

```
$ ros2 param set /patrol turn_rate -2.0
Setting parameter failed: turn_rate must be finite and in [-1.0, 1.0]

$ ros2 param get /patrol turn_rate
Double value is: 0.3            # старое значение сохранено
```

NaN через CLI передать нельзя, он проверяется тестами чистой функции:
`test_nan_invalid`, `test_infinity_invalid`, `test_nan_hz_rejected_state_preserved`
(см. `tests.txt`).

## 6. Actions

```
$ ros2 action list -t
/turtle1/rotate_absolute [turtlesim_msgs/action/RotateAbsolute]

$ ros2 interface list | grep -ci clear
0
```

В ROS 2 Lyrical действие `/clear` из turtlesim удалено (ни action, ни сервис),
поэтому готовое действие — `/turtle1/rotate_absolute`:

```
$ ros2 interface show turtlesim_msgs/action/RotateAbsolute
# The desired heading in radians
float32 theta
---
# The angular displacement in radians to the starting position
float32 delta
---
# The remaining rotation in radians
float32 remaining

$ ros2 topic echo /turtle1/pose --once | head -3
x: 5.114436626434326
y: 5.066862106323242
theta: 0.22384290397167206

$ ros2 action send_goal /turtle1/rotate_absolute turtlesim_msgs/action/RotateAbsolute "{theta: 2.0}"
Waiting for an action server to become available...
Sending goal:
     theta: 2.0

Goal accepted with ID: 7e8e2104d1174aa7a683d8acb586a3e1

Result:
    delta: 0.0

Goal finished with status: ABORTED
```

Статус `ABORTED` ожидаем: patrol непрерывно публикует `cmd_vel` (10 Гц), а
turtlesim прерывает выполнение действия вращения при поступлении команды
скорости — пример отмены цели конкурирующим управляющим сигналом.

Отличие запроса (goal) от цели/итога (result), два предложения:
Запрос (goal) — сообщение с параметрами, которое клиент отправляет серверу
однократно в начале действия (здесь «поверни на theta = 2.0 рад»), тогда как
результат (result) сервер возвращает только по завершении и содержит итог
(здесь `delta` — фактически пройденный угол; при `ABORTED` — 0.0). Промежуточный
прогресс — отдельный поток сообщений feedback (здесь `remaining`), не являющийся
ни запросом, ни результатом.
