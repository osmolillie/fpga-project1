import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def reset(dut):
    """Start the clock, hold reset for a couple of cycles, then release it."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.en.value = 0

    for _ in range(3):
        await RisingEdge(dut.clk)

    dut.rst.value = 0
    await RisingEdge(dut.clk)

async def tick(dut):
    """Advance one clock cycle and return the counter value AFTER that edge."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")  # let the flip-flop outputs settle
    return int(dut.count.value)

@cocotb.test()
async def test_reset_clears_count(dut):
    await reset(dut)
    assert int(dut.count.value) == 0, f"Reset failed: count is {int(dut.count.value)}"
    dut._log.info("Reset test passed")

@cocotb.test()
async def test_counts_when_enabled(dut):
    await reset(dut)
    dut.en.value = 1
    for expected in range(1, 6):
        assert await tick(dut) == expected

@cocotb.test()
async def test_holds_when_disabled(dut):
    await reset(dut)
    dut.en.value = 1
    await tick(dut)
    assert await tick(dut) == 2
    dut.en.value = 0
    for _ in range(5):
        assert await tick(dut) == 2

@cocotb.test()
async def test_wraps_around(dut):
    await reset(dut)
    width = len(dut.count)
    max_value = 2**width - 1
    dut.en.value = 1
    for _ in range(max_value):
        await tick(dut)
    assert int(dut.count.value) == max_value
    assert await tick(dut) == 0
    assert await tick(dut) == 1

@cocotb.test()
async def test_random_against_model(dut):
    await reset(dut)
    width = len(dut.count)
    model = 0
    rng = random.Random(1234)
    for cycle in range(2000):
        rst = 1 if rng.random() < 0.02 else 0
        en = rng.getrandbits(1)
        dut.rst.value = rst
        dut.en.value = en
        if rst:
            model = 0
        elif en:
            model = (model + 1) % 2**width
        got = await tick(dut)
        assert got == model, f"cycle {cycle}: rst={rst} en={en} expected {model}, got {got}"