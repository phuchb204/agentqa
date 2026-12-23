# Bằng chứng chạy RQ3 với model thật

## Cấu hình

- LLM agent dùng `opencode_go:deepseek-v4.1-flash`.
- Decision model dùng `opencode_go_decision:gemini-decision-2` ở chế độ `native_systemone`.
- Bộ benchmark gồm 9 case trên Taskboard, Shopflow và Canvasdesk, 5 arm, mỗi arm 45 lượt.
- Chạy với manifest `benchmarks/experiments/rq3-final.yaml`.

## Lệnh tái hiện

```text
uv run --env-file .env --locked python tools/run_final_research.py --stage rq3 --out-dir .temp/rq3-real-v2
```

Kết quả được ghi tại `.temp/rq3-real-v2/`. File `checkpoint.jsonl` chứa từng lượt, `slots.jsonl` chứa bản xuất slot, `metrics.json` chứa số liệu tổng hợp và `integrity.json` chứa kiểm tra toàn vẹn.

## Kết quả

| Arm | Oracle success | Product pass | Thời gian trung bình | Chi phí ghi nhận | Ghi chú |
|---|---:|---:|---:|---:|---|
| `cascade_agent` | 20/45 | 15/45 | 21,32 giây | 0,0138 USD | 74 lần escalation, 27 lượt degraded |
| `llm_agent` | 21/44 lượt có oracle | 21/44 | 30,85 giây | 0,0112 USD | 1 lượt lỗi, 44 lượt hoàn tất |
| `healing_replay` | 45/45 | 30/45 | 4,38 giây | 0 USD | 10 sửa đúng, 25 sửa sai, 5 từ chối |
| `static_baseline` | 25/45 | 25/45 | 2,73 giây | 0 USD | baseline |
| `strict_replay` | 25/45 | 25/45 | 2,93 giây | 0 USD | baseline |

Các con số được đọc từ `metrics.json`, không chọn riêng những lượt đạt kết quả tốt. `recompute_matches=true` và `recompute_diffs=[]` trong `run-summary.json`.

## Diễn giải và giới hạn

Cascade có 20 lượt hoàn thành đúng theo oracle, nhưng product pass chỉ là 15 lượt vì gate nghiêm ngặt từ chối các lượt degraded hoặc thiếu bằng chứng. Cờ `degraded` được giữ nguyên theo đặc tả, không được xóa để tăng điểm.

Chi phí của provider có cả `provider_report` và `pinned_list_price`, vì vậy số tiền trong lần chạy này là số ghi nhận của pipeline, chưa phải hóa đơn đối soát cuối kỳ. Kết quả hiện chỉ đánh giá trên ba ứng dụng benchmark mô phỏng. Đồ án chưa kiểm thử website bên ngoài đang vận hành, nên chưa đủ bằng chứng để kết luận có thể đưa hệ thống vào vận hành thực tế không giám sát.

## Thay đổi hạ tầng đi kèm

- Đồng nhất cả ba manifest RQ1–RQ3 với cặp `deepseek-v4.1-flash` và `gemini-decision-2`.
- Supervisor live đọc lỗi khởi động Windows bằng `errors="replace"` và giữ lại thông báo dài hơn để chẩn đoán.
- Công cụ chạy thực nghiệm nhận `--manifest` để chạy lại một manifest cụ thể mà không sửa bản lịch sử.
