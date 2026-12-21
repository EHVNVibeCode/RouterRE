#!/bin/sh
# Điểm vào duy nhất được rcS gọi: /data/boot.sh
# Chỉ delegate sang bộ hook có cấu trúc trong /data/hook
exec /bin/sh /data/hook/boot.sh
