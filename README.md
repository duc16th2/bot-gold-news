# bot-gold-news

Bot tổng hợp dữ liệu vàng, tin tức và lịch kinh tế, gửi báo cáo Telegram.

## Chạy local

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Điền các giá trị trong .env
python bot.py --dry
python bot.py
```

`--dry` chỉ in báo cáo, vẫn gọi API AI nếu được cấu hình.

## Chọn AI

Bot tự chọn nhà cung cấp đầu tiên có API key theo thứ tự:

1. Claude — `ANTHROPIC_API_KEY`
2. OpenAI — `OPENAI_API_KEY`
3. Grok — `XAI_API_KEY`

Key rỗng hoặc chỉ có khoảng trắng được bỏ qua. Không có key nào thì dùng từ khóa.
Không cần `AI_PROVIDER`; giá trị cũ của biến này không còn ảnh hưởng đến lựa chọn.
Muốn dùng một nhà cung cấp cụ thể, chỉ cấu hình key của nhà cung cấp đó.

OpenAI mặc định dùng `gpt-6.2-astra`, đổi bằng `OPENAI_MODEL` sang model hỗ trợ Chat Completions và JSON mode. Claude giữ model cũ, có thể đổi bằng `ANTHROPIC_MODEL`.
Grok mặc định dùng `grok-4.7`, có thể đổi bằng `XAI_MODEL` sang model hỗ trợ Chat Completions và JSON mode.
Khi API lỗi hoặc kết quả không hợp lệ, bot ghi cảnh báo và dùng từ khóa; không tự chuyển sang nhà cung cấp khác.

### API key OpenAI

Tạo key tại [OpenAI API Platform](https://platform.openai.com/api-keys), có thể đăng nhập bằng cùng tài khoản đang dùng Codex, rồi điền vào `OPENAI_API_KEY` trong `.env`.
Phiên đăng nhập Codex/ChatGPT không cung cấp API key cho bot. [Thanh toán API tách riêng với ChatGPT](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform).
Không commit key; `.env` được bỏ qua bởi Git.

### API key Grok

Tạo API key tại [xAI Console](https://console.x.ai), rồi cấu hình `.env`:

```env
XAI_API_KEY=điền_key_của_bạn
XAI_MODEL=grok-4.7
```

Bot dùng [Chat Completions API](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions) để phân tích tin đã thu thập.

## GitHub Actions

Workflow chạy thực tế là `.github/workflows/gold.yml` (kích hoạt thủ công). `gold.yml` ở thư mục gốc là mẫu có lịch chạy.
Trong **Settings → Secrets and variables → Actions**, cấu hình:

- Secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `OPENAI_API_KEY` cho OpenAI, `ANTHROPIC_API_KEY` cho Claude hoặc `XAI_API_KEY` cho Grok.
- Variables (tùy chọn): `OPENAI_MODEL`, `ANTHROPIC_MODEL`, `XAI_MODEL`. Nhà cung cấp tự được chọn theo các secrets có sẵn.

## Kiểm thử

```sh
python -m unittest discover -s tests -v
```

Các bài kiểm thử giả lập HTTP, không gọi AI thật hoặc gửi Telegram.
