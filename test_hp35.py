"""
Tests for hp35.py (HP-35 style RPN calculator).

Run with:
    pytest test_hp35.py

The calculator is a Qt widget, so a QApplication is required. We force the
"offscreen" platform so the tests run headless (e.g. in CI).
"""

import math
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

try:  # PySide6 preferred, matching hp35.py
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt, QEvent
    from PySide6.QtGui import QKeyEvent
except ImportError:  # pragma: no cover - fallback path
    from PySide2.QtWidgets import QApplication
    from PySide2.QtCore import Qt, QEvent
    from PySide2.QtGui import QKeyEvent

from hp35 import RPNCalculator


# --------------------------------------------------------------------- fixtures
@pytest.fixture(scope="session")
def qapp():
    """A single QApplication for the whole test session."""
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def calc(qapp):
    """A fresh calculator for each test."""
    c = RPNCalculator()
    yield c
    c.close()


def enter_number(calc, text):
    """Helper: type a number (digits, '.', '-') and press ENTER.

    A leading '-' is applied with CHS *after* the digits are typed, since
    CHS on a non-entering calculator negates the stack's X register rather
    than the pending entry.
    """
    negative = text.startswith("-")
    if negative:
        text = text[1:]
    for ch in text:
        if ch == ".":
            calc._on_decimal()
        else:
            calc._on_digit(ch)
    if negative:
        calc._on_chs()
    calc._on_enter()


# ------------------------------------------------------------------ entry tests
def test_digit_entry(calc):
    calc._on_digit("1")
    calc._on_digit("2")
    calc._on_digit("3")
    assert calc.entry == "123"
    assert calc.entering is True


def test_leading_zero_is_replaced(calc):
    calc._on_digit("0")
    calc._on_digit("5")
    assert calc.entry == "5"


def test_decimal_point(calc):
    calc._on_digit("3")
    calc._on_decimal()
    calc._on_digit("1")
    calc._on_decimal()  # second decimal ignored
    assert calc.entry == "3.1"


def test_decimal_starts_with_zero(calc):
    calc._on_decimal()
    assert calc.entry == "0."


def test_enter_commits_and_lifts(calc):
    calc._on_digit("5")
    calc._on_enter()
    assert calc.stack[0] == 5.0
    assert calc.stack[1] == 5.0
    assert calc.entering is False


def test_backspace(calc):
    calc._on_digit("1")
    calc._on_digit("2")
    calc._on_digit("3")
    calc._on_backspace()
    assert calc.entry == "12"
    calc._on_backspace()
    calc._on_backspace()
    assert calc.entry == ""
    assert calc.entering is False
    assert calc.stack[0] == 0.0


# --------------------------------------------------------------- arithmetic ops
def test_addition(calc):
    enter_number(calc, "2")
    calc._on_digit("3")
    calc._on_binary("+")
    assert calc.stack[0] == 5.0


def test_subtraction_is_y_minus_x(calc):
    enter_number(calc, "9")
    calc._on_digit("4")
    calc._on_binary("-")
    assert calc.stack[0] == 5.0


def test_multiplication(calc):
    enter_number(calc, "6")
    calc._on_digit("7")
    calc._on_binary("*")
    assert calc.stack[0] == 42.0


def test_division(calc):
    enter_number(calc, "8")
    calc._on_digit("2")
    calc._on_binary("/")
    assert calc.stack[0] == 4.0


def test_division_by_zero_is_inf(calc):
    enter_number(calc, "1")
    calc._on_digit("0")
    calc._on_binary("/")
    assert math.isinf(calc.stack[0])


def test_power(calc):
    enter_number(calc, "2")
    calc._on_digit("3")
    calc._on_binary("pow")
    assert calc.stack[0] == 8.0


def test_power_negative_base_fractional_exponent_is_nan(calc):
    enter_number(calc, "-1")
    calc._on_digit("0")
    calc._on_decimal()
    calc._on_digit("5")
    calc._on_binary("pow")
    assert math.isnan(calc.stack[0])


def test_power_zero_to_negative_is_nan(calc):
    # 0 ** -1 raises ZeroDivisionError in Python; the calculator must
    # degrade to NaN rather than crash.
    enter_number(calc, "0")
    calc._on_digit("1")
    calc._on_chs()
    calc._on_binary("pow")
    assert math.isnan(calc.stack[0])


def test_binary_op_lifts_on_next_entry(calc):
    enter_number(calc, "2")
    calc._on_digit("3")
    calc._on_binary("+")  # stack[0] == 5, lift_on_next_entry == True
    calc._on_digit("4")
    assert calc.stack[1] == 5.0
    assert calc.entry == "4"


# ------------------------------------------------------------------ CHS / clear
def test_chs_on_entry(calc):
    calc._on_digit("5")
    calc._on_chs()
    assert calc.entry == "-5"
    calc._on_chs()
    assert calc.entry == "5"


def test_chs_on_exponent(calc):
    calc._on_digit("1")
    calc._on_eex()
    calc._on_digit("5")
    calc._on_chs()
    assert calc.entry == "1e-5"


def test_chs_on_stack(calc):
    enter_number(calc, "5")
    calc._on_chs()
    assert calc.stack[0] == -5.0


def test_clx(calc):
    calc._on_digit("7")
    calc._on_clx()
    assert calc.stack[0] == 0.0
    assert calc.entering is False
    assert calc.entry == ""


def test_clr(calc):
    enter_number(calc, "7")
    calc._on_arc()
    calc._on_clr()
    assert calc.stack == [0.0, 0.0, 0.0, 0.0]
    assert calc.arc_mode is False
    assert calc.entering is False


# ------------------------------------------------------------------ unary funcs
def test_sqrt(calc):
    enter_number(calc, "9")
    calc._on_unary("sqrt")
    assert calc.stack[0] == 3.0


def test_sqrt_of_negative_is_nan(calc):
    enter_number(calc, "-4")
    calc._on_unary("sqrt")
    assert math.isnan(calc.stack[0])


def test_reciprocal(calc):
    enter_number(calc, "4")
    calc._on_unary("inv")
    assert calc.stack[0] == 0.25


def test_reciprocal_of_zero_is_inf(calc):
    enter_number(calc, "0")
    calc._on_unary("inv")
    assert math.isinf(calc.stack[0])


def test_log10(calc):
    enter_number(calc, "100")
    calc._on_unary("log")
    assert calc.stack[0] == pytest.approx(2.0)


def test_ln(calc):
    enter_number(calc, "1")
    calc._on_unary("ln")
    assert calc.stack[0] == pytest.approx(0.0)


def test_exp(calc):
    enter_number(calc, "0")
    calc._on_unary("exp")
    assert calc.stack[0] == pytest.approx(1.0)


def test_sin(calc):
    enter_number(calc, "0")
    calc._on_unary("sin")
    assert calc.stack[0] == pytest.approx(0.0)


def test_cos(calc):
    enter_number(calc, "0")
    calc._on_unary("cos")
    assert calc.stack[0] == pytest.approx(1.0)


def test_tan(calc):
    enter_number(calc, "0")
    calc._on_unary("tan")
    assert calc.stack[0] == pytest.approx(0.0)


def test_arc_mode_toggles(calc):
    assert calc.arc_mode is False
    calc._on_arc()
    assert calc.arc_mode is True
    calc._on_arc()
    assert calc.arc_mode is False


def test_arcsin(calc):
    calc._on_arc()
    enter_number(calc, "1")
    calc._on_unary("sin")
    assert calc.stack[0] == pytest.approx(math.pi / 2)


def test_arccos(calc):
    calc._on_arc()
    enter_number(calc, "1")
    calc._on_unary("cos")
    assert calc.stack[0] == pytest.approx(0.0)


def test_arctan(calc):
    calc._on_arc()
    enter_number(calc, "1")
    calc._on_unary("tan")
    assert calc.stack[0] == pytest.approx(math.pi / 4)


def test_arcsin_out_of_range_is_nan(calc):
    calc._on_arc()
    enter_number(calc, "2")
    calc._on_unary("sin")
    assert math.isnan(calc.stack[0])


# ------------------------------------------------------------------ stack ops
def test_swap(calc):
    enter_number(calc, "1")
    calc._on_digit("2")
    calc._on_swap()
    assert calc.stack[0] == 1.0
    assert calc.stack[1] == 2.0


def test_roll_down(calc):
    enter_number(calc, "1")
    enter_number(calc, "2")
    enter_number(calc, "3")
    # stack is [3, 3, 2, 1]
    calc._on_rolldown()
    assert calc.stack == [3.0, 2.0, 1.0, 3.0]


# ------------------------------------------------------------------ memory / eex
def test_sto_and_rcl(calc):
    enter_number(calc, "5")
    calc._on_sto()
    assert calc.memory == 5.0
    calc._on_clx()
    calc._on_rcl()
    assert calc.stack[0] == 5.0


def test_eex(calc):
    calc._on_eex()
    assert calc.entry == "1e"
    calc._on_digit("3")
    calc._on_enter()
    assert calc.stack[0] == 1000.0


def test_pi(calc):
    calc._on_pi()
    assert calc.stack[0] == pytest.approx(math.pi)


# -------------------------------------------------------------------- display
def test_format_nan(calc):
    assert calc._format(float("nan")) == "NaN"


def test_format_inf(calc):
    assert calc._format(float("inf")) == "∞"
    assert calc._format(float("-inf")) == "-∞"


def test_format_zero(calc):
    assert calc._format(0.0) == "0"


def test_format_number(calc):
    assert calc._format(1.5) == "1.5"


def test_display_updates(calc):
    calc._on_digit("4")
    calc._on_digit("2")
    assert calc.display.text() == "42"


# ------------------------------------------------------------------- keyboard
def test_keyboard_digit(calc):
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_5, Qt.NoModifier, "5")
    calc.keyPressEvent(event)
    assert calc.entry == "5"


def test_keyboard_enter(calc):
    calc._on_digit("5")
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_Return, Qt.NoModifier, "\r")
    calc.keyPressEvent(event)
    assert calc.stack[0] == 5.0
    assert calc.stack[1] == 5.0


def test_keyboard_operator(calc):
    enter_number(calc, "2")
    calc._on_digit("3")
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_Plus, Qt.NoModifier, "+")
    calc.keyPressEvent(event)
    assert calc.stack[0] == 5.0


def test_keyboard_backspace(calc):
    calc._on_digit("1")
    calc._on_digit("2")
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_Backspace, Qt.NoModifier, "\b")
    calc.keyPressEvent(event)
    assert calc.entry == "1"


def test_keyboard_escape_clears_x(calc):
    calc._on_digit("7")
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier, "\x1b")
    calc.keyPressEvent(event)
    assert calc.stack[0] == 0.0
    assert calc.entering is False
