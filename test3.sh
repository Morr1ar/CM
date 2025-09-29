#!/bin/bash
# Первый запуск
python emulator.py --vfs ./vfs --script ./startup1.sh
# Второй запуск с другим скриптом
python emulator.py --vfs ./vfs --script ./startup2.sh
