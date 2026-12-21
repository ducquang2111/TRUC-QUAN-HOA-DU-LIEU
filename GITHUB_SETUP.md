# Đưa dự án lên GitHub bằng VS Code

Tên hiển thị học phần: **TRỰC QUAN HOÁ DỮ LIỆU**. Tên repository khuyến nghị dễ dùng trong URL: **TRUC-QUAN-HOA-DU-LIEU**.

## Trước tiên: kiểm tra quyền phát hành
Khuyến nghị tạo **Private** để giữ nguyên nhóm, báo cáo, tài liệu giảng viên và dữ liệu. Chỉ chuyển Public khi quyền phân phối tài liệu học phần, dữ liệu OpenAQ và thông tin thành viên đã được xác nhận. Tệp lớn nhất trong kiểm kê khoảng 17,2 MB; không cần Git LFS cho các tệp đang có. App.zip trùng bốn file chức năng đã nằm trong App, giữ nguyên theo bản gốc.

## Tạo một repo RIÊNG
1. Mở VS Code > File > Open Folder > chính xác thư mục `Data Visualization` (không mở Documents).
2. Mở Terminal > New Terminal. Kiểm tra `pwd`; thư mục này trước đây được Git nhận là nằm trong kho cha `/Users/ducquang/Documents`. Không chạy git add/commit ở kho cha.
3. Khởi tạo Git **trong dự án** và xác nhận lại:

```bash
git init -b main
git rev-parse --show-toplevel
```

Chỉ tiếp tục nếu dòng kết quả kết thúc bằng `/Data Visualization`. Nếu Git trả về `Documents`, dừng lại.

## Commit dữ liệu
```bash
git add -- README.md GITHUB_SETUP.md .gitignore requirements.txt App Content Data Source Report.pdf Slide.pptx App.zip
git status --short | head -40
git diff --cached --stat | tail -8
git commit -m "Add Data Visualization coursework and PM2.5 project documentation"
```

Danh sách staging chỉ chứa file của dự án. Kiểm tra README, dữ liệu/thông tin cá nhân và quyền sử dụng trước commit. Không commit .DS_Store, môi trường Python hay thư mục node_modules.

## GitHub và push

Tạo repository **Private**, rỗng tại https://github.com/new; tên `TRUC-QUAN-HOA-DU-LIEU`; không chọn thêm README, .gitignore hay license ở GitHub vì đã có local. Với tài khoản cá nhân ducquang2111:

```bash
git remote -v
git remote add origin https://github.com/ducquang2111/TRUC-QUAN-HOA-DU-LIEU.git
git push -u origin main
```

Nếu `origin` đã tồn tại, phải kiểm tra URL trước khi thay đổi. Không dùng force push. Xác thực GitHub qua VS Code/browser nếu được yêu cầu.

Sau khi push:

```bash
git status
git log -1 --oneline
git remote -v
```

Dự kiến link sau khi tự tạo: https://github.com/ducquang2111/TRUC-QUAN-HOA-DU-LIEU. Link này chưa được xác nhận là đã tồn tại. Mở trên GitHub kiểm tra README tổng, README từng mục, báo cáo, slide và dung lượng. Nếu muốn demo web online, cân nhắc GitHub Pages sau khi xác nhận điều kiện quyền sử dụng/công khai; demo local luôn được qua `python3 -m http.server 8000`.

## Cập nhật về sau
```bash
git status --short
git add -- README.md App/README.md
git commit -m "Update project documentation"
git push
```

Chọn chính xác tệp thay đổi, không tự động lấy toàn bộ Documents.
