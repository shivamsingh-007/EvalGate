from __future__ import annotations

from app.reporting.chart_data import moving_average


class TestMovingAverage:
    def test_window_smaller_than_data(self):
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = moving_average(values, 3)
        assert result == [None, None, 2.0, 3.0, 4.0]

    def test_window_larger_than_data(self):
        values = [1.0, 2.0]
        result = moving_average(values, 7)
        assert result == [None, None]

    def test_exact_window(self):
        values = [1.0, 2.0, 3.0]
        result = moving_average(values, 3)
        assert result == [None, None, 2.0]

    def test_single_value(self):
        values = [5.0]
        result = moving_average(values, 1)
        assert result == [5.0]

    def test_known_sequence(self):
        values = [10.0, 20.0, 30.0, 40.0, 50.0]
        result = moving_average(values, 2)
        assert result == [None, 15.0, 25.0, 35.0, 45.0]

    def test_window_7_default(self):
        values = [1.0] * 10
        result = moving_average(values)
        assert result[:6] == [None] * 6
        assert result[6:] == [1.0] * 4
