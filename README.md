# Robotics workspace — PR05

Практическая работа PR05: запуск системы через ROS 2 launch, namespace,
переназначение топиков, QoS reliability и запись/повтор потока через rosbag2
в формате MCAP. Проверяется несовместимость подписчика `reliable` с
издателем `best_effort`, её исправление и доставка сообщения при replay.
Окружение: ROS 2 Lyrical, тип позы `turtlesim_msgs/msg/Pose`.

## Требования

- ROS 2 Lyrical с `rclpy`, `geometry_msgs`, `rcl_interfaces`, `turtlesim_msgs`,
  `turtlesim`, `launch`, `launch_ros`, `ros2bag`, `colcon`;
- workspace собран из корня репозитория `/home/danil/robotics_ws`;
- turtlesim запускается отдельно и остаётся глобальным узлом `/turtlesim`.

## Сборка

```bash
source /opt/ros/lyrical/setup.bash
cd /home/danil/robotics_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch course_bringup patrol.launch.py --show-args
```

Launch принимает аргументы `namespace`, `record`, `bag_dir` и
`subscriber_reliability`. Узлы `patrol`, `pose_relay` и `pose_subscriber`
работают в namespace `/robot_a`. Относительный выход patrol `cmd_vel`
переназначается на глобальный `/turtle1/cmd_vel`.

## Запуск и проверка QoS

Во всех терминалах подключите окружение:

```bash
source /opt/ros/lyrical/setup.bash
cd /home/danil/robotics_ws
source install/setup.bash
```

Терминал A — turtlesim:

```bash
ros2 run turtlesim turtlesim_node
```

Терминал B — сначала воспроизведение несовместимости: издатель `pose_relay`
предлагает `best_effort`, а подписчик запрашивает `reliable`.

```bash
ros2 launch course_bringup patrol.launch.py \
  namespace:=robot_a subscriber_reliability:=reliable record:=false
```

Терминал C — видимость и QoS топика, затем ожидаемый timeout надёжного echo:

```bash
ros2 node list
ros2 topic list
ros2 topic info /robot_a/sensor_pose --verbose
mkdir -p evidence/pr05
timeout 3s ros2 topic echo /robot_a/sensor_pose \
  --qos-reliability reliable --once \
  > evidence/pr05/qos-before.txt 2>&1
```

Таймаут здесь ожидаем. В `qos-before.txt` должна быть диагностика
несовместимости политики `RELIABILITY`.

Остановите launch в терминале B через `Ctrl+C`, затем запустите исправленный
вариант:

```bash
ros2 launch course_bringup patrol.launch.py \
  namespace:=robot_a subscriber_reliability:=best_effort record:=false
```

В терминале C теперь должно прийти сообщение:

```bash
timeout 5s ros2 topic echo /robot_a/sensor_pose \
  --qos-reliability best_effort --once \
  > evidence/pr05/qos-after.txt 2>&1
```

## Запись MCAP и replay

Остановите launch без записи. Запустите систему вместе с recorder:

```bash
ros2 launch course_bringup patrol.launch.py \
  namespace:=robot_a subscriber_reliability:=best_effort \
  record:=true bag_dir:=evidence/pr05/bag
```

Подождите несколько секунд и остановите launch через `Ctrl+C`, чтобы recorder
закрыл bag. Проверьте запись и сохраните её metadata:

```bash
ros2 bag info evidence/pr05/bag
ros2 bag info evidence/pr05/bag >> evidence/pr05/qos-after.txt 2>&1
cp evidence/pr05/bag/metadata.yaml evidence/pr05/bag-metadata.yaml
```

Ожидается один поток `/robot_a/sensor_pose`. Для replay сначала остановите
launch, чтобы живой relay не публиковал сообщения в тот же топик. В одном
терминале запустите:

```bash
ros2 bag play evidence/pr05/bag \
  --qos-profile-overrides-path config/qos-overrides.yaml
```

Пока bag проигрывается, в другом терминале проверьте сообщение и добавьте его
в evidence:

```bash
timeout 5s ros2 topic echo /robot_a/sensor_pose \
  --qos-reliability best_effort --once \
  >> evidence/pr05/qos-after.txt 2>&1
```

Override `config/qos-overrides.yaml`:

```yaml
/robot_a/sensor_pose:
  reliability: best_effort
  history: keep_last
  depth: 10
```

## QoS и узлы

`pose_relay` читает глобальный `/turtle1/pose` и публикует относительный
`sensor_pose` с reliability `best_effort`. В namespace `robot_a` его полное
имя — `/robot_a/sensor_pose`. `pose_subscriber` также использует относительное
имя и получает reliability из аргумента `subscriber_reliability`.

Топик может отображаться в `ros2 topic list`, даже если совместимой доставки
нет. Политики QoS должны согласоваться: издатель `best_effort` не обслуживает
подписчика, который требует `reliable`. После переключения подписчика на
`best_effort` сообщение приходит как в живой системе, так и при replay с
override.

## Тесты и evidence

```bash
colcon test
colcon test-result --verbose
python3 .course-kit/v1/tools/check_practice.py PR05 --submission .
```

`evidence/pr05/` содержит `qos-before.txt`, `qos-after.txt`,
`bag-metadata.yaml` и `report.json`. В отчёте поле `commit` должно указывать
на уже созданный коммит реализации; поэтому реализация и финальный отчёт
фиксируются отдельными коммитами. Также требуется запись PR05 в `AI_USAGE.md`.
