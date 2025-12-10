#!/usr/bin/env python3

import time

from performance_optimizer.one_click_optimizer import OneClickOptimizer
from performance_optimizer.log_manager import AutoLogManager, LogConfig


# Smoke test quick optimization (no assertions, just ensure it runs)
def test_quick_opt():
    opt = OneClickOptimizer()
    result = opt.optimize_system_quick()
    assert isinstance(result, dict)
    assert 'overall_success' in result


# Smoke test log manager startup/stop
def test_log_manager():
    cfg = LogConfig(auto_cleanup=False)
    lm = AutoLogManager(config=cfg)
    lm.stop_monitoring()


if __name__ == '__main__':
    test_quick_opt()
    test_log_manager()
    print('smoke tests passed')
