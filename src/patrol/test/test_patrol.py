from patrol.patrol import choose_cmd, PARAM_RANGES, PatrolNode, valid_param
import pytest
import rclpy
from rclpy.parameter import Parameter


class FakePose:
    pass


class FakePublisher:

    def __init__(self):
        self.msgs = []

    def publish(self, msg):
        self.msgs.append(msg)


@pytest.fixture
def node():
    rclpy.init(args=None)
    node = PatrolNode()
    yield node
    node.destroy_node()
    rclpy.shutdown()


def timer_period_s(node):
    return node.timer.timer_period_ns / 1e9


def active_timers(node):
    return [t for t in node.timers if not t.is_canceled()]


def test_no_pose_yields_zero_cmd():
    cmd = choose_cmd(None, 0.5, 0.3)
    assert cmd.linear.x == 0.0
    assert cmd.linear.y == 0.0
    assert cmd.angular.z == 0.0


def test_pose_yields_patrol_cmd():
    cmd = choose_cmd(FakePose(), 0.5, 0.3)
    assert cmd.linear.x == 0.5
    assert cmd.angular.z == 0.3


def test_choose_cmd_uses_parameters():
    cmd = choose_cmd(FakePose(), 0.25, -0.75)
    assert cmd.linear.x == 0.25
    assert cmd.angular.z == -0.75


def test_defaults_accepted():
    assert valid_param('linear_speed', 0.5)
    assert valid_param('turn_rate', 0.3)
    assert valid_param('publish_hz', 10.0)


def test_range_bounds_accepted():
    for name, (lo, hi) in PARAM_RANGES.items():
        assert valid_param(name, lo)
        assert valid_param(name, hi)


def test_hz_change_10_to_5_valid():
    assert valid_param('publish_hz', 10.0)
    assert valid_param('publish_hz', 5.0)


def test_hz_zero_invalid():
    assert not valid_param('publish_hz', 0.0)


def test_hz_negative_invalid():
    assert not valid_param('publish_hz', -10.0)
    assert not valid_param('turn_rate', -1.5)
    assert not valid_param('linear_speed', -0.1)


def test_hz_above_max_invalid():
    assert not valid_param('publish_hz', 30.5)
    assert not valid_param('linear_speed', 1.1)
    assert not valid_param('turn_rate', 1.5)


def test_nan_invalid():
    nan = float('nan')
    assert not valid_param('publish_hz', nan)
    assert not valid_param('linear_speed', nan)
    assert not valid_param('turn_rate', nan)


def test_infinity_invalid():
    assert not valid_param('publish_hz', float('inf'))
    assert not valid_param('publish_hz', float('-inf'))


def test_non_numeric_invalid():
    for bad in ('10', None, [10], True):
        assert not valid_param('publish_hz', bad)


def test_timer_period_matches_default_hz(node):
    assert node.get_parameter('publish_hz').value == 10.0
    assert timer_period_s(node) == 0.1


def test_valid_hz_change_recreates_timer(node):
    results = node.set_parameters(
        [Parameter('publish_hz', Parameter.Type.DOUBLE, 5.0)])
    assert results[0].successful
    assert node.get_parameter('publish_hz').value == 5.0
    assert timer_period_s(node) == 0.2
    assert active_timers(node) == [node.timer]


def test_zero_hz_rejected_state_preserved(node):
    results = node.set_parameters(
        [Parameter('publish_hz', Parameter.Type.DOUBLE, 0.0)])
    assert not results[0].successful
    assert results[0].reason
    assert node.get_parameter('publish_hz').value == 10.0
    assert timer_period_s(node) == 0.1
    assert active_timers(node) == [node.timer]


def test_negative_hz_rejected_state_preserved(node):
    results = node.set_parameters(
        [Parameter('publish_hz', Parameter.Type.DOUBLE, -1.0)])
    assert not results[0].successful
    assert node.get_parameter('publish_hz').value == 10.0
    assert timer_period_s(node) == 0.1


def test_nan_hz_rejected_state_preserved(node):
    results = node.set_parameters(
        [Parameter('publish_hz', Parameter.Type.DOUBLE, float('nan'))])
    assert not results[0].successful
    assert node.get_parameter('publish_hz').value == 10.0
    assert timer_period_s(node) == 0.1


def test_invalid_param_rejects_whole_request(node):
    result = node.set_parameters_atomically([
        Parameter('publish_hz', Parameter.Type.DOUBLE, 5.0),
        Parameter('linear_speed', Parameter.Type.DOUBLE, 2.0),
    ])
    assert not result.successful
    assert result.reason
    assert node.get_parameter('publish_hz').value == 10.0
    assert timer_period_s(node) == 0.1


def test_timer_callback_publishes_parametrized_cmd(node):
    node.set_parameters([Parameter('linear_speed', Parameter.Type.DOUBLE, 0.2)])
    node.set_parameters([Parameter('turn_rate', Parameter.Type.DOUBLE, -0.4)])
    node.pose = FakePose()
    fake_pub = FakePublisher()
    node.cmd_pub = fake_pub
    node.timer_callback()
    assert len(fake_pub.msgs) == 1
    assert fake_pub.msgs[0].linear.x == 0.2
    assert fake_pub.msgs[0].angular.z == -0.4


def test_timer_callback_zero_cmd_without_pose(node):
    node.pose = None
    fake_pub = FakePublisher()
    node.cmd_pub = fake_pub
    node.timer_callback()
    assert fake_pub.msgs[0].linear.x == 0.0
    assert fake_pub.msgs[0].angular.z == 0.0
