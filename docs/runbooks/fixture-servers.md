# Khởi chạy các ứng dụng fixture

Ba ứng dụng fixture dùng cho benchmark của AgentQA nằm trong `benchmarks/apps`. Launcher tạo sẵn namespace `demo`, tài khoản `alice` và dữ liệu mẫu cho mỗi ứng dụng.

## Chạy cả ba ứng dụng

Từ thư mục gốc repo:

```text
start-fixtures.cmd
```

Các URL mặc định là:

- Taskboard: `http://127.0.0.1:8101/demo/login`
- Shopflow: `http://127.0.0.1:8102/demo/login`
- Canvasdesk: `http://127.0.0.1:8103/demo/login`

Launcher in mật khẩu tài khoản thử nghiệm và control token cho từng ứng dụng. Nhấn `Ctrl+C` trong cửa sổ launcher để dừng toàn bộ server.

## Chạy một ứng dụng

```text
uv run --locked python tools/start_fixture_servers.py --app taskboard --port 8101
uv run --locked python tools/start_fixture_servers.py --app shopflow --port 8102
uv run --locked python tools/start_fixture_servers.py --app canvasdesk --port 8103
```

Hoặc mở trực tiếp `start-taskboard.cmd`, `start-shopflow.cmd` hay `start-canvasdesk.cmd`.

Có thể đổi namespace bằng `--namespace ten_namespace`. Khi chạy cả ba ứng dụng, có thể đổi từng cổng bằng `--taskboard-port`, `--shopflow-port` và `--canvasdesk-port`.
