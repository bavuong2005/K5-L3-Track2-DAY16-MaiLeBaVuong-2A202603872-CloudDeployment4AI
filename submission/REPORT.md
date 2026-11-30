# Báo cáo Day 16 · Triển khai chatbot trên cloud

## Lượt chạy

| Trường | Giá trị |
| --- | --- |
| Họ tên và MSSV | Mai Lê Bá Vương · 2A202603872 |
| Cloud và cách triển khai | AWS CLI + CloudFormation, account cá nhân |
| Tên lab và Region | day16-2a202603872-cli · ap-southeast-2 (Sydney) |
| Release, provider và model | v1 · gemini · gemini-3.5-flash-lite |
| Image digest | sha256:777b4c5486cce8d77e8436d8f26256fc05ce09b8c2d642268bd8642ed03c7e00 |

## Deploy và kiểm chứng API

Image được push lên ECR và chạy trên ECS Fargate. Model cuối cùng là Gemini 3.5 Flash-Lite; cập nhật model runtime tái sử dụng image digest v1.

Bằng chứng cập nhật stack và triển khai:

```text
Waiting for changeset to be created..
Waiting for stack create/update to complete
Successfully created/updated stack - day16-2a202603872-cli
Deployed v1 (sha256:777b4c5486cce8d77e8436d8f26256fc05ce09b8c2d642268bd8642ed03c7e00). Run aws/lab.sh endpoint to get the task URL.
```

Trạng thái ECS service được lưu trước cleanup:

```json
{
    "Status": "ACTIVE",
    "Desired": 1,
    "Running": 1,
    "Pending": 0
}
```

Smoke test cloud kiểm tra health, version và chat:

```text
DAY16_SMOKE {"status": "ok", "version": "v1", "model": "gemini-3.5-flash-lite", "provider": "gemini", "request_id": "49659163149243ae9664bc245a9903ff", "reply": "Theo ghi chú Day 16, việc triển khai chatbot trên cloud (AWS hoặc GCP) gồm các bước chính sau:\n\n1. **Lưu trữ Image (Container Registry):** \n   - Đẩy (push) Docker image của chatbot lên **AWS ECR** (hoặc **GCP Artifact Registry**).\n2. **Cấu hình & Chạy dịch vụ (Compute & Orchestration):**\n   - **AWS:** Sử dụng **ECS** để lập lịch dịch vụ và **Fargate** để cung cấp tài nguyên tính toán (không cần quản lý server).\n   - **GCP:** Sử dụng **Cloud Run** để triển khai và chạy container trực tiếp.\n3. **Giám sát (Logging):**\n   - Gửi toàn bộ nhật ký hoạt động (logs) của chatbot về **AWS CloudWatch** (hoặc **Cloud Logging** trên GCP) để theo dõi và gỡ lỗi."}
```

Health trả status=ok, release v1, provider gemini, model gemini-3.5-flash-lite. Reply là câu trả lời thật từ API cloud, request_id được đối chiếu bên dưới.

## Đối chiếu log


```text
INFO:     chat_ok request_id=49659163149243ae9664bc245a9903ff version=v1 latency_ms=3662 tool_calls=2
```

Request ID trong response và CloudWatch trùng nhau: 49659163149243ae9664bc245a9903ff. Release v1, latency_ms=3662 (3.662 giây), tool_calls=2; các số này lấy theo log thực tế.

## Danh tính, đường request và secret

Danh tính deploy là IAM user day16-2a202603872, dùng profile day16 trong account cá nhân. Console truy cập bằng AWS Builder ID; MFA vuong-phone đã đăng ký. Đã cấu hình ngân sách cảnh báo tháng 5 USD; cảnh báo không tự dừng tài nguyên.

CloudFormation tạo task execution role. ECS/Fargate dùng role này để pull image từ ECR repo của stack, gửi stdout/stderr sang CloudWatch và đọc đúng ARN Secrets Manager secret. Role này không phải credential AWS được cấp trực tiếp cho mã chatbot. Template không cấu hình task role vì ứng dụng gọi LLM bằng API key, không dùng AWS SDK.

Request từ máy học viên đi tới public IPv4 của Fargate task trên TCP 8080 qua đường mạng VPC và security group chỉ nhận public IPv4 học viên /32. VPC có hai public subnet ở hai AZ và route tới Internet Gateway. Task gọi provider LLM qua HTTPS 443; template không có ALB/API Gateway. Script endpoint tìm public IP của task healthy hiện tại.

Học viên tự chạy create-secret để lưu key từ .env vào Secrets Manager cùng account/Region. Task definition tham chiếu secret ARN trong Secrets; ECS dùng execution role đọc giá trị khi task khởi động rồi inject LLM_API_KEY. Key không nằm trong Docker image. Secret nằm ngoài CloudFormation stack nên phải lên lịch xóa riêng.

## Dọn tài nguyên

Đã lưu bằng chứng deploy/verify/log trước khi cleanup. Đã chạy từ checkout gốc, giữ đúng LAB_NAME, Region và account:


```bash
./aws/lab.sh destroy 2>&1 | tee submission/evidence/cleanup.txt
```

Kết quả:

```text
cleanup_ok lab=day16-2a202603872-cli
```

Sau đó lên lịch xóa secret tự tạo:

```bash
aws secretsmanager delete-secret --region "$AWS_REGION" --secret-id "$AWS_LLM_SECRET_ARN" --output json | tee submission/evidence/delete-secret.json
```

Kết quả (đã che account ID):

```json
{
  "ARN": "arn:aws:secretsmanager:ap-southeast-2:[ACCOUNT_ID]:secret:day16/day16-2a202603872-cli/llm-api-key/gemini-QD3lV6",
  "Name": "day16/day16-2a202603872-cli/llm-api-key/gemini",
  "DeletionDate": "2026-12-30T21:03:15.430000+07:00"
}
```

Stack đã được script xác nhận cleanup thành công. Secret được lên lịch xóa ngày 30/12/2026 lúc 21:03:15.430 (UTC+7). DeletionDate xác nhận lịch xóa, không khẳng định secret đã bị xóa vật lý ngay.

Access key tạo riêng cho lab đã được Deactivate; ảnh AWS Console xác nhận trạng thái Inactive. Chưa có xác nhận đã Delete key, nên chỉ ghi nhận đã vô hiệu hóa, chưa ghi nhận đã xóa.

## Phần tự chọn hoặc lỗi còn gặp

Không thực hiện L4 trong lượt core này.

- Bash/MSYS tạo file tạm theo đường dẫn /tmp nhưng AWS CLI Windows không đọc được file URI đó. Đã sửa aws/lab.sh chuyển đường dẫn file cho AWS CLI sang dạng Windows và ngăn MSYS đổi tên tài nguyên AWS thành đường dẫn máy.
- Smoke test gặp UnicodeEncodeError với stdout cp1258 khi in tiếng Việt. Đã sửa app/smoke.py xuất UTF-8; đây là script kiểm chứng local, không cần rebuild runtime để dùng sửa đổi đó.
- Gemini 3.1 Flash-Lite gặp ReadTimeout và GoogleAPIError. Phép thử trực tiếp trả HTTP 503 UNAVAILABLE với thông báo model quá tải; retry giới hạn ba lần vẫn thất bại.
- Đã thử Gemini 3.5 Flash-Lite bằng cùng key, nhận HTTP 200 và function call lookup_lab_topic, rồi cập nhật model runtime của ECS bằng deploy v1. Verify cloud cuối cùng thành công và có chat_ok khớp request ID.

Các bằng chứng nộp nằm trong evidence/: cp0.txt (cấu hình ban đầu), secret-metadata.json (secret tự tạo), llm-settings.txt (model cuối cùng), deploy-v1-gemini35.txt, service-v1.json, image-v1.json, verify-v1.txt, request-log-v1.json, cleanup.txt và delete-secret.json. Các định danh tài khoản riêng đã được che trong bản nộp. Model ban đầu ở cp0.txt khác model cuối ở llm-settings.txt do đã xử lý lỗi quá tải như mô tả trên.
