# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ XÂY DỰNG AGENTQA

Chương này trình bày cơ sở lý thuyết và các công nghệ mà đồ án sử dụng để xây dựng nền tảng AgentQA. Nội dung chương đi từ nền tảng mô hình ngôn ngữ lớn (§2.1), khái niệm tác tử AI và computer-use agent (§2.2), các kỹ thuật quan sát trang web cho agent (§2.3), mô hình quyết định Jev cùng kiến trúc cascade (§2.4), công nghệ tự động hóa trình duyệt Playwright (§2.5), đến các phương pháp kiểm chứng và tự phục hồi trong kiểm thử web (§2.6). Phần cuối chương tổng hợp các công nghệ đã chọn và vai trò của từng công nghệ trong hệ thống (§2.7).

## 2.1. Mô hình ngôn ngữ lớn

### 2.1.1. Kiến trúc Transformer và quá trình huấn luyện

Mô hình ngôn ngữ lớn (LLM) hiện đại được xây dựng trên kiến trúc Transformer do Vaswani và cộng sự công bố năm 2017 [13]. Khác với các mạng hồi tiếp xử lý văn bản tuần tự từng từ một, Transformer dùng cơ chế tự chú ý (self-attention) cho phép mô hình cân nhắc đồng thời mọi vị trí trong câu, nhờ đó huấn luyện song song được trên khối lượng dữ liệu rất lớn. Một khối Transformer cơ bản gồm lớp tự chú ý đa đầu (multi-head attention), mạng truyền thẳng (feed-forward network), chuẩn hóa và kết nối tắt; mô hình sinh văn bản bằng cách dự đoán token kế tiếp dựa trên các token đã có. Hình 2.1 minh họa kiến trúc lược giản của một khối Transformer.

[[FIG]]
path: diagrams/png/h2_1_transformer.png
caption: Hình 2.1. Kiến trúc Transformer lược giản
source: Vẽ lại theo [13]
[[/FIG]]

Quá trình tạo ra một LLM thường gồm hai giai đoạn. Giai đoạn tiền huấn luyện (pretraining) cho mô hình học cấu trúc ngôn ngữ và tri thức thế giới từ kho văn bản khổng lồ bằng mục tiêu tự giám sát (dự đoán token bị che hoặc token kế tiếp). Giai đoạn tinh chỉnh (fine-tuning) điều chỉnh mô hình cho các nhiệm vụ cụ thể, thường kèm học tăng cường từ phản hồi con người để mô hình trả lời hữu ích và an toàn hơn. Brown và cộng sự [2] đã chứng minh bước ngoặt về quy mô: khi mô hình đủ lớn, nó có thể thực hiện nhiều nhiệm vụ mới chỉ từ vài ví dụ trong lời nhắc (prompt) mà không cần cập nhật trọng số. Đây là tiền đề để dùng LLM làm "bộ não" cho các hệ thống agent.

### 2.1.2. Khả năng suy luận và học trong ngữ cảnh

Khả năng học trong ngữ cảnh (in-context learning) cho phép mô hình tiếp nhận nhiệm vụ, ví dụ và ngữ cảnh ngay trong prompt [2]. Khi được yêu cầu "suy nghĩ từng bước", mô hình sinh ra chuỗi lập luận trung gian trước khi trả lời, giúp cải thiện độ chính xác ở các bài toán nhiều bước. Yao và cộng sự [16] đã phát triển ý tưởng này thành mô hình ReAct, trong đó mô hình xen kẽ giữa suy luận (thought) và hành động (action), đồng thời quan sát kết quả hành động để điều chỉnh kế hoạch – trình bày chi tiết ở §2.2.1.

Trong AgentQA, LLM đảm nhiệm vai trò chính sách ra quyết định: nhận mục tiêu kiểm thử, ảnh chụp trạng thái trang và lịch sử các bước đã thực hiện, mô hình trả về hành động kế tiếp dưới dạng một đối tượng JSON có cấu trúc gồm loại hành động, đối tượng tác động, giá trị cần nhập và lý do. Việc ràng buộc đầu ra theo lược đồ JSON giúp chương trình phía sau phân tích cú pháp một cách xác định, đồng thời cho phép ghi vết lý do ra quyết định của từng bước. Prompt của hệ thống được đánh phiên bản để bảo đảm khả năng tái lập thí nghiệm.

### 2.1.3. Token, chi phí và các hạn chế

LLM xử lý văn bản theo đơn vị token – các mảnh từ hoặc ký tự được tách theo thuật toán thống kê. Mỗi lần gọi API, nhà cung cấp tính phí theo số token đầu vào (prompt) và đầu ra (kết quả sinh), đồng thời giới hạn tổng số token trong một ngữ cảnh (context window). Với hệ thống agent, chi phí này nhân lên theo số bước: mỗi bước phải gửi lại trạng thái trang và lịch sử, nên việc kiểm soát kích thước ngữ cảnh có ý nghĩa quyết định đến chi phí vận hành. Hạn chế này định hình thiết kế quan sát của đồ án: trang được nén về dạng văn bản ngữ nghĩa với ngân sách 8 KB mỗi bước thay vì gửi toàn bộ DOM hay ảnh chụp màn hình (§2.3).

Bên cạnh chi phí, LLM còn ba hạn chế quan trọng khác đối với bài toán này. Thứ nhất, mô hình có thể sinh thông tin không đúng thực tế (ảo giác); trong ngữ cảnh agent, ảo giác biểu hiện thành việc chọn selector không tồn tại hoặc khẳng định mục tiêu đã hoàn thành khi chưa có bằng chứng. Thứ hai, đầu ra của mô hình mang tính ngẫu nhiên ở một mức độ nhất định, khiến kết quả chạy có thể khác nhau giữa các lần; hệ thống cần ghi vết phiên bản mô hình, tham số sinh và lưu kết quả chạy để có thể tái lập và phân tích. Thứ ba, nội dung trang web là dữ liệu không đáng tin: kẻ tấn công có thể chèn chỉ dẫn độc hại vào trang để lừa agent thực hiện hành vi ngoài ý muốn (prompt injection) [4]. Với hệ thống kiểm thử, hướng xử lý phù hợp là coi nội dung trang là dữ liệu thuần túy, tách biệt khỏi chỉ dẫn hệ thống và giới hạn tập hành động cho phép.

## 2.2. AI agent và computer-use agent

### 2.2.1. Tác tử AI và mô hình ReAct

Tác tử AI (AI agent) là hệ thống có khả năng tự chủ nhận trạng thái môi trường, ra quyết định và thực thi hành động nhằm đạt mục tiêu, theo vòng lặp quan sát – quyết định – hành động. Với sự xuất hiện của LLM, mô hình ngôn ngữ trở thành bộ phận ra quyết định của tác tử, còn các công cụ (tool) đóng vai trò giác quan và tay chân của hệ thống.

ReAct [16] là khuôn mẫu nền tảng cho các tác tử dùng LLM. Mô hình sinh xen kẽ hai loại đầu ra: suy luận (thought) giúp hệ thống phân tích tình huống và điều chỉnh kế hoạch; hành động (action) tác động lên môi trường; sau mỗi hành động, hệ thống quan sát (observation) kết quả và đưa vào ngữ cảnh cho bước tiếp theo. Thực nghiệm của nhóm tác giả trên các bài toán hỏi đáp và môi trường quyết định cho thấy việc xen kẽ suy luận với hành động giúp giảm ảo giác và cải thiện hiệu quả so với chỉ sinh hành động hoặc chỉ suy luận [16]. Hình 2.2 minh họa vòng lặp ReAct.

[[FIG]]
path: diagrams/png/h2_2_react.png
caption: Hình 2.2. Vòng lặp ReAct: suy luận xen kẽ hành động
source: Vẽ lại theo [16]
scale: 0.75
[[/FIG]]

### 2.2.2. Computer-use agent

Computer-use agent là lớp tác tử thao tác trên giao diện máy tính như con người: đọc màn hình, di chuột, nhấp chuột và gõ bàn phím. Tháng 10 năm 2024, Anthropic công bố tính năng computer use cho Claude 3.5 Sonnet: mô hình nhận ảnh chụp màn hình và trả về các thao tác con trỏ, bàn phím ở dạng API công khai bản thử nghiệm [21]. Tháng 1 năm 2025, OpenAI ra mắt mô hình Computer-Using Agent (CUA) kết hợp năng lực thị giác của GPT-4o với suy luận tăng cường học tăng cường, vận hành một trình duyệt ảo trong sản phẩm Operator [28]. Song song với các sản phẩm thương mại, cộng đồng mã nguồn mở phát triển các thư viện như browser-use cho phép lập trình viên dựng agent điều khiển trình duyệt bằng LLM với giao diện lập trình đơn giản [22].

Đặc điểm chung của các computer-use agent hiện nay là quan sát chủ yếu bằng ảnh chụp màn hình, ra quyết định từng bước bằng mô hình lớn và thực thi thao tác cấp thấp. Chính vì vậy chúng tiêu tốn nhiều token hình ảnh ở mỗi bước, khó can thiệp vào quyết định và kết quả không tất định. Đồ án kế thừa ý tưởng tác tử điều khiển trình duyệt nhưng điều chỉnh ba điểm cho mục đích kiểm thử: quan sát dạng văn bản ngữ nghĩa để tiết kiệm chi phí, cho phép chọn chế độ quan sát ảnh để đối chứng, và tách tầng kiểm chứng kết quả ra khỏi quyết định của agent.

### 2.2.3. Vòng lặp quan sát – quyết định – hành động – kiểm chứng của AgentQA

[[FIG]]
path: diagrams/png/h2_3_vong_lap_agentqa.png
caption: Hình 2.3. Vòng lặp quan sát – quyết định – hành động – kiểm chứng của AgentQA
source: Nhóm thực hiện
scale: 0.60
[[/FIG]]

Trên nền tảng ReAct và đặc thù kiểm thử, vòng lặp agent của AgentQA gồm bốn pha (Hình 2.3). Pha quan sát thu thập trạng thái trang (địa chỉ, tiêu đề, danh sách phần tử tương tác, văn bản hiển thị) và đóng gói thành ảnh chụp quan sát chuẩn hóa. Pha quyết định đưa ảnh chụp này cùng mục tiêu và lịch sử bước đã làm vào chính sách (policy) để sinh hành động kế tiếp; chính sách có thể là LLM thuần hoặc kiến trúc cascade trình bày ở §2.4. Pha thực thi biến hành động thành thao tác thật trên trình duyệt qua Playwright (§2.5) và ghi nhận kết quả từng bước (thành công, lỗi, thời gian, token). Pha kiểm chứng chạy các assertion sau khi agent kết thúc, độc lập với quyết định của agent, để chốt kết luận đạt/không đạt.

Kiến trúc được chia thành các mô-đun tách biệt theo trách nhiệm: mô-đun hợp đồng dữ liệu định nghĩa các mô hình dùng chung; mô-đun mô hình chuẩn hóa việc gọi LLM và Jev; mô-đun agent chứa quan sát, chính sách và thực thi; mô-đun kiểm chứng chứa checker và phục hồi; mô-đun nền tảng tổ chức chạy và thu thập số liệu. Ranh giới giữa các mô-đun được cưỡng chế bằng công cụ kiểm tra phụ thuộc (import-linter) ngay trong quy trình tích hợp liên tục, nhờ đó ba nhóm công việc có thể phát triển song song trên cùng một kho mã. Mỗi bước chạy ghi lại hành động, lý do, token tiêu thụ và kích thước quan sát; toàn bộ các bước hợp thành bản ghi lần chạy phục vụ phân tích ở Chương 3.

## 2.3. Kỹ thuật quan sát trang web cho AI agent

### 2.3.1. Quan sát theo DOM và cây trợ năng

Với agent điều khiển trình duyệt, chất lượng quan sát quyết định chất lượng hành động. Cách quan sát truyền thống là trích xuất DOM – cây toàn bộ phần tử HTML của trang. DOM chứa đầy đủ thông tin nhưng thường rất lớn và nhiễu: một trang hiện đại có thể có hàng nghìn nút với lớp CSS, thuộc tính theo dõi và nội dung ẩn. Đưa toàn bộ DOM vào ngữ cảnh vừa tốn token vừa làm giảm độ chính xác của mô hình. Cây trợ năng (accessibility tree – a11y) do trình duyệt dựng cho các công nghệ hỗ trợ là dạng quan sát ngữ nghĩa gọn hơn: mỗi phần tử tương tác được biểu diễn bằng vai trò (role), nhãn (name) và trạng thái, phù hợp với mục tiêu "chọn đúng nút để nhấn" của agent.

Nghiên cứu của Agent-E [1] cho thấy hiệu quả của việc "chưng cất" DOM: thay vì đưa toàn bộ cây, hệ thống chọn lọc các phần tử liên quan đến nhiệm vụ theo từng bước, nhờ đó giảm nhiễu và tăng tỉ lệ hoàn thành. Bộ đánh giá Online-Mind2Web [14] cũng chuẩn hóa quan sát đầu vào của agent thành DOM kèm ảnh chụp màn hình, trong đó DOM chứa các thuộc tính ngữ nghĩa như nhãn aria và văn bản nút. Trong AgentQA, pha quan sát trích các phần tử tương tác thuộc nhóm liên kết, nút, ô nhập, hộp chọn và vùng văn bản; mỗi phần tử được biểu diễn bằng một dòng văn bản gồm loại thẻ, mã định danh (nếu có) và nhãn hiển thị rút gọn, kèm phần văn bản nhìn thấy của trang. Cách biểu diễn này đủ để mô hình chọn hành động, đồng thời cho phép tầng chính sách ánh xạ trực tiếp lựa chọn sang bộ định vị Playwright.

### 2.3.2. Quan sát bằng ảnh và kỹ thuật Set-of-Mark

Hướng đối lập là quan sát bằng ảnh chụp màn hình, giao cho mô hình đa phương thức vừa "nhìn" vừa quyết định. Cách này gần với trải nghiệm người dùng và xử lý tốt các thành phần đồ họa, nhưng gặp bài toán căn chỉnh (grounding): mô hình phải chỉ ra tọa độ của phần tử cần tác động, và sai số ở bước này lan truyền sang toàn bộ chuỗi hành động. SeeAct [17] phân tích hiện tượng này và cho thấy chiến lược căn chỉnh quyết định thành công của agent thị giác. Để giảm khó khăn, WebVoyager [5] dùng kỹ thuật Set-of-Mark: các phần tử tương tác trên ảnh được đánh dấu bằng nhãn số, mô hình chỉ cần chọn nhãn thay vì đoán tọa độ. Nhược điểm cố hữu của quan sát ảnh là chi phí token cao (ảnh chiếm nhiều token hơn văn bản), độ trễ lớn và phụ thuộc chất lượng mô hình thị giác.

### 2.3.3. Quan sát hybrid và ngân sách ngữ cảnh

Thực tế nghiên cứu cho thấy không có chế độ quan sát nào thắng tuyệt đối: Agent-E [1] đạt kết quả cao khi chỉ dùng văn bản (khoảng 73,2% theo công bố của nhóm tác giả), trong khi WebVoyager [5] lại cần thêm thông tin thị giác ở các trang phức tạp. Hướng dung hòa là quan sát hybrid: dùng văn bản ngữ nghĩa làm mặc định vì rẻ và nhanh, chỉ gọi ảnh khi văn bản không đủ để quyết định. Đồ án chọn hướng này và lượng hóa bằng ngân sách cứng: mỗi ảnh chụp quan sát tối đa 8 KB, phần vượt quá bị cắt tỉa có kiểm soát và đánh dấu trạng thái cắt trong dữ liệu. Bảng 2.1 so sánh ba chế độ quan sát.

[[TABLE]]
caption: Bảng 2.1. So sánh ba chế độ quan sát trang web
source: Tổng hợp từ [1], [5], [14], [17] và thiết kế nội bộ của nhóm
| Tiêu chí | Văn bản DOM/a11y | Ảnh chụp màn hình | Hybrid |
|---|---|---|---|
| Thông tin đầu vào | Cấu trúc và ngữ nghĩa phần tử | Hình ảnh toàn trang | Văn bản mặc định, ảnh khi cần |
| Chi phí token mỗi bước | Thấp, kiểm soát được bằng ngân sách | Cao (ảnh chiếm nhiều token) | Thấp ở đa số bước, tăng khi leo thang |
| Độ trễ | Thấp | Cao hơn | Trung bình |
| Điểm mạnh | Ổn định, dễ ánh xạ sang locator, dễ ghi vết | Xử lý tốt thành phần đồ họa, gần trải nghiệm người | Cân bằng chi phí và độ bao phủ |
| Điểm yếu | Bỏ sót thành phần thuần hình ảnh | Bài toán căn chỉnh, kém tất định | Cần cơ chế leo thang hợp lý |
| Sử dụng trong AgentQA | Chế độ mặc định | Chế độ đối chứng RQ1 | Kiến trúc mục tiêu |
[[/TABLE]]

## 2.4. Mô hình quyết định Jev và kiến trúc cascade

### 2.4.1. Ba primitive Choice, Noul và Score

Jev là mô hình quyết định (decision model) của TypeSafe, thuộc nhóm "System One" – mô hình đưa ra quyết định có cấu trúc thay vì sinh văn bản tự do [33]. Jev nhận đầu vào là trạng thái (state) dạng văn bản và một hoặc nhiều câu hỏi có kiểu xác định, trả về câu trả lời kèm xác suất và độ tự tin thay vì văn xuôi [29]. Mô hình được cung cấp qua OpenRouter với định danh `typesafe/jev-1.13`, phát hành tháng 9 năm 2026 [29]. Ba primitive câu hỏi của Jev được tóm tắt trong Bảng 2.2.

[[TABLE]]
caption: Bảng 2.2. Ba primitive câu hỏi của Jev
source: [29], [33]
| Primitive | Câu hỏi trả lời | Kết quả nhận được |
|---|---|---|
| Choice | Chọn một phương án trong tập phương án cho trước | Phương án được chọn, xác suất từng phương án và độ tự tin |
| Noul | Một mệnh đề đúng hay sai | Xác suất mệnh đề đúng, giá trị trong khoảng từ 0 đến 1 |
| Score | Vị trí của đầu vào trên thang có thứ tự do người dùng mô tả | Điểm số kỳ vọng, xác suất từng mức và độ tự tin |
[[/TABLE]]

Ba đặc điểm kỹ thuật của Jev có ý nghĩa với đồ án. Thứ nhất, đầu ra có kiểu xác định nên mã chương trình rẽ nhánh trực tiếp, không cần bước trích xuất JSON dễ lỗi như với LLM. Thứ hai, mỗi câu trả lời kèm xác suất, cho phép đặt ngưỡng tự tin và chuyển sang phương án dự phòng khi mô hình chưa chắc chắn. Thứ ba, Noul không có trường độ tự tin riêng mà dùng trực tiếp giá trị xác suất; trong khi Choice và Score có trường độ tự tin tổng hợp mức độ tập trung của phân phối [29]. Các đặc điểm này khiến Jev phù hợp với các quyết định đóng trong vòng lặp agent: chọn loại hành động, chọn phần tử tác động, xác nhận mục tiêu đã đạt.

### 2.4.2. Cơ chế fan-out và ngưỡng tự tin

Một điểm mạnh về chi phí của Jev là khả năng fan-out: nhiều câu hỏi độc lập được gửi trong cùng một yêu cầu trên cùng một trạng thái, thay vì gọi mô hình riêng cho từng câu; tài liệu OpenRouter giới thiệu ví dụ về một yêu cầu chứa đồng thời câu hỏi Choice, Noul và Score [29]. Cách gọi gộp này giảm số lượt gọi mạng và lượng trạng thái phải truyền lặp lại. Theo khảo sát tài liệu của nhóm, trạng thái và câu hỏi gửi tới Jev giới hạn trong khoảng 32 nghìn token, mỗi câu hỏi Choice tối đa 255 phương án, và mô hình có mức dao động nhỏ giữa các lần gọi – do đó phiên bản mô hình cần được ghim cố định cho thí nghiệm [29], [33]. Về chi phí, khảo sát của nhóm ngày 25/09/2026 ghi nhận mức giá khoảng 0,042 USD cho một triệu token đầu vào, token đầu ra không tính phí; một lần gọi thử với 276 token đầu vào tốn khoảng 0,0000116 USD (số liệu khảo sát nội bộ của nhóm, chưa phải kết quả thực nghiệm chính thức). Các số liệu cộng đồng về độ trễ (trung vị khoảng 150–180 ms mỗi quyết định) là số liệu tự báo cáo và cần được kiểm chứng lại bằng thực nghiệm của đồ án.

Trong AgentQA, Jev được dùng cho các quyết định đóng của bước agent. Từ ảnh chụp quan sát, hệ thống liệt kê các ứng viên tác động: các phần tử có thể nhấn (liên kết, nút) và các ô nhập (input, textarea); mỗi ứng viên được gán khóa và mô tả ngắn, ưu tiên bộ định vị theo mã định danh, nếu không có thì dùng nhãn hiển thị. Một yêu cầu Jev duy nhất chứa các câu hỏi: chọn loại hành động (click, fill, finish, other); chọn ứng viên nhấn; chọn ô nhập; xác nhận mục tiêu đã đạt (Noul); xác nhận tình trạng bế tắc (Noul). Kết quả được đối chiếu với các ngưỡng cấu hình: ngưỡng xác nhận hoàn thành 0,8, ngưỡng bế tắc 0,8 và ngưỡng tự tin tối thiểu cho lựa chọn hành động 0,6.

### 2.4.3. Cascade Jev – LLM và nguyên tắc fail-closed

Jev không sinh được văn bản tự do – ví dụ nội dung cần gõ vào ô nhập hoặc bộ định vị mới khi không có ứng viên phù hợp – nên đồ án dùng kiến trúc cascade: Jev xử lý các quyết định đóng, LLM xử lý phần sinh văn bản và nhận leo thang khi Jev không đủ tự tin [29], [33]. Thứ tự ưu tiên của cascade được thiết kế theo nguyên tắc an toàn:

1. Nếu xác suất hoàn thành mục tiêu đạt ngưỡng 0,8 thì kết thúc vòng lặp bằng hành động `finish`, kể cả khi mô hình đề xuất hành động khác.
2. Nếu xác suất bế tắc đạt ngưỡng 0,8 thì leo thang sang LLM để tìm hướng khác.
3. Nếu loại hành động là `click` và độ tự tin chọn phần tử đạt ngưỡng 0,6 thì thực thi nhấn trực tiếp, không cần gọi LLM.
4. Nếu loại hành động là `fill` và độ tự tin đạt ngưỡng thì gọi LLM với một prompt nhỏ chỉ để sinh nội dung cần gõ, sau đó thực thi nhập liệu.
5. Các trường hợp còn lại – hành động `other`, thiếu ứng viên, độ tự tin thấp, lỗi gọi mạng, lỗi định dạng, giá trị xác suất ngoài khoảng hợp lệ – đều leo thang sang LLM.

Nguyên tắc xuyên suốt là fail-closed: khi không chắc chắn hoặc dữ liệu trả về bất thường, hệ thống chuyển sang phương án dự phòng thay vì hành động liều lĩnh. Đặc biệt, thiếu câu trả lời xác nhận hoàn thành thì không được kết thúc sớm, và mọi quyết định của Jev đều được ghi vết trong trường lý do của hành động (loại hành động, phần tử, độ tự tin, phiên bản mô hình) để phục vụ phân tích chi phí và chất lượng ở giai đoạn thực nghiệm. Hình 2.4 minh họa luồng fan-out và cascade.

[[FIG]]
path: diagrams/png/h2_4_jev_cascade.png
caption: Hình 2.4. Luồng fan-out và cascade Jev – LLM
source: Nhóm thực hiện
[[/FIG]]

## 2.5. Playwright và tự động hóa trình duyệt

### 2.5.1. Kiến trúc và cơ chế hoạt động

Playwright là thư viện tự động hóa trình duyệt mã nguồn mở do Microsoft phát hành năm 2020, kế thừa kinh nghiệm của nhóm tác giả từng xây dựng Puppeteer [27], [32]. Playwright điều khiển các bản trình duyệt Chromium, Firefox và WebKit (nhân của Safari) qua các giao thức riêng: với Chromium là Chrome DevTools Protocol (CDP), với Firefox và WebKit là giao thức tương ứng do nhóm tự phát triển. Khác với mô hình yêu cầu – trả lời qua HTTP của Selenium WebDriver [30], Playwright duy trì kết nối WebSocket thường trực tới trình duyệt, nhờ đó giảm độ trễ và cho phép theo dõi sự kiện trang theo thời gian thực [27]. Thư viện hỗ trợ nhiều ngôn ngữ lập trình (JavaScript/TypeScript, Python, Java, C#) và cung cấp cơ chế ngữ cảnh trình duyệt (browser context) biệt lập, thuận tiện cho việc chạy song song nhiều kịch bản. Hình 2.5 minh họa kiến trúc.

[[FIG]]
path: diagrams/png/h2_5_playwright.png
caption: Hình 2.5. Kiến trúc Playwright
source: Vẽ lại theo [27]
[[/FIG]]

### 2.5.2. Locator, auto-waiting và trace

Playwright cung cấp hệ thống bộ định vị (locator) theo hướng ưu tiên ngữ nghĩa: ngoài CSS selector và XPath, thư viện hỗ trợ tìm theo vai trò, nhãn, văn bản hiển thị và thuộc tính kiểm thử, giúp kịch bản gắn với ý nghĩa phần tử thay vì cấu trúc DOM. Cơ chế tự chờ (auto-waiting) kiểm tra điều kiện sẵn sàng của phần tử trước khi hành động và tự thử lại trong khoảng thời gian cho phép, giảm các lỗi bất đồng bộ – một nguồn flaky test phổ biến [12]. Playwright còn có trình xem vết (trace viewer) ghi lại ảnh chụp, hoạt động mạng và nhật ký từng bước để gỡ lỗi, cùng bộ chạy kiểm thử và báo cáo tích hợp [27].

AgentQA sử dụng Playwright bản Python ở chế độ bất đồng bộ vì ba lý do. Thứ nhất, API bất đồng bộ phù hợp với vòng lặp agent vốn phải chờ mạng và chờ trang xen kẽ. Thứ hai, cơ chế auto-waiting và locator ngữ nghĩa nâng độ ổn định của các hành động do agent phát ra, vốn có thể không hoàn hảo. Thứ ba, kết nối CDP và trace viewer hữu ích cho việc thu thập số liệu và gỡ lỗi thí nghiệm. Trong hệ thống, bộ thực thi ánh xạ bốn loại hành động của agent (điều hướng, nhấn, nhập, kết thúc) sang API Playwright, mỗi hành động có thời gian chờ giới hạn để bước lỗi không treo toàn bộ kịch bản; mọi lỗi thực thi được bắt và ghi vào kết quả bước thay vì làm sập chương trình.

### 2.5.3. So sánh với Selenium và Cypress

Bảng 2.3 so sánh ba công cụ tự động hóa phổ biến theo các tiêu chí ảnh hưởng đến lựa chọn công nghệ của đồ án.

[[TABLE]]
caption: Bảng 2.3. So sánh Selenium, Cypress và Playwright
source: Tổng hợp từ [7], [23], [27], [30]
| Tiêu chí | Selenium | Cypress | Playwright |
|---|---|---|---|
| Cơ chế điều khiển | Giao thức W3C WebDriver qua HTTP | Chạy trong trình duyệt | Giao thức riêng/CDP qua WebSocket |
| Trình duyệt hỗ trợ | Nhiều trình duyệt chính | Chủ yếu Chromium, Firefox; WebKit hạn chế | Chromium, Firefox, WebKit |
| Ngôn ngữ lập trình | Nhiều ngôn ngữ | JavaScript/TypeScript | Nhiều ngôn ngữ (có Python) |
| Tự chờ phần tử | Không mặc định, phải viết tường minh | Có | Có |
| Đa tab, đa ngữ cảnh | Có | Hạn chế | Có |
| Ghi vết phục vụ gỡ lỗi | Qua hệ sinh thái bên thứ ba | Thời gian thực trong trình duyệt | Trace viewer tích hợp |
| Điểm yếu chính | Độ trễ giao thức, dễ flaky nếu viết ẩu | Giới hạn môi trường chạy, ít ngôn ngữ | Còn non trẻ so với Selenium |
[[/TABLE]]

Playwright được chọn cho đồ án nhờ ba ưu điểm khớp với yêu cầu: hỗ trợ Python bất đồng bộ, hệ thống locator – auto-waiting ngữ nghĩa và khả năng ghi vết phục vụ thu thập số liệu. Selenium vẫn là công cụ được nghiên cứu nhiều nhất trong học thuật [7] nên được giữ làm bối cảnh so sánh; Cypress không phù hợp với yêu cầu điều khiển đa trình duyệt và tích hợp Python của hệ thống.

## 2.6. Kiểm chứng và tự phục hồi trong kiểm thử web

### 2.6.1. Sinh assertion từ ngôn ngữ tự nhiên

Assertion (điều kiện khẳng định) là thành phần cốt lõi quyết định một ca kiểm thử đạt hay không: nếu thiếu assertion đúng, một hệ thống tự động hóa chạy trơn tru vẫn có thể kết luận sai. Trong kiểm thử web, assertion thường kiểm tra sự hiện diện của văn bản, trạng thái phần tử, giá trị ô nhập hoặc địa chỉ trang. Hướng nghiên cứu sinh ca kiểm thử và điều kiện kiểm chứng từ mô tả ngôn ngữ tự nhiên đang phát triển mạnh trong cộng đồng kiểm thử web [7]. Ở phiên bản hiện tại, AgentQA định nghĩa đặc tả assertion gồm mã định danh, loại kiểm chứng (văn bản hiển thị, địa chỉ chứa chuỗi) và giá trị kỳ vọng; tầng kiểm chứng thực thi đặc tả này bằng mã chạy trên trình duyệt và trả về trạng thái đạt, không đạt hoặc lỗi kèm thông tin chi tiết. Hướng mở rộng của đồ án là dùng LLM sinh mã assertion từ mô tả tiếng Việt và kiểm chứng chéo mã sinh ra trước khi đưa vào bộ kịch bản.

### 2.6.2. Các thuật toán phục hồi locator

Như đã phân tích ở Chương 1, phục hồi locator là hướng nghiên cứu có nền tảng vững chắc. Ba nhóm thuật toán tiêu biểu gồm: sinh locator bền vững ngay từ đầu (Robula+ [8]); tìm lại phần tử theo độ tương đồng đa thuộc tính khi locator cũ hỏng (Similo [9]); và dùng LLM hỗ trợ ánh xạ phần tử theo ngữ nghĩa (Similo-LLM [10]). Nghiên cứu trong nước của Nguyễn và cộng sự [11] cũng đóng góp thuật toán sinh và chọn locator theo cấu trúc ngữ nghĩa. Ở góc độ sản phẩm, Katalon tích hợp sẵn cơ chế tự phục hồi: khi mã định danh phần tử thay đổi, công cụ phân tích DOM hiện tại và tìm phần tử tương ứng theo văn bản, vị trí và cấu trúc lân cận rồi tiếp tục chạy kịch bản [25]. Điểm chung của các phương pháp là chúng chỉ báo cáo "kịch bản chạy tiếp được" mà ít khi lượng hóa trường hợp phục hồi sai – tương tác nhầm phần tử nhưng kịch bản vẫn báo đạt. Đồ án thiết kế cơ chế phục hồi theo hướng ngữ nghĩa trước, dùng ảnh như phương án dự phòng, và đo ba chỉ số tách biệt: phát hiện đúng thay đổi, phục hồi đúng, phục hồi sai.

### 2.6.3. Đánh giá bằng đột biến giao diện

Để đo năng lực của cơ chế phục hồi, cần một nguồn "đáp án chuẩn" có kiểm soát. Phân tích đột biến (mutation analysis) là kỹ thuật kinh điển cho mục đích này: hệ thống tạo các sai lệch nhỏ có chủ đích lên đối tượng kiểm thử, sau đó đo xem bộ kiểm thử có phát hiện được các sai lệch đó hay không [6]. Với kiểm thử web, MaewU [15] chuyển ý tưởng lên tầng giao diện: thay vì sửa mã nguồn, khung này đột biến DOM động ngay trong trình duyệt theo 16 toán tử, mô phỏng chín nhóm lỗi giao diện rút ra từ 250 báo cáo lỗi thực tế, từ đó chấm điểm độ đầy đủ của bộ kiểm thử. Đồ án tiếp thu hướng này ở mức đơn giản hóa phù hợp thời lượng: xây dựng công cụ sinh biến thể giao diện từ một ứng dụng web mẫu bằng các thay đổi văn bản có khai báo (đổi mã định danh, đổi nhãn nút, đổi cấu trúc cục bộ), mỗi biến thể đi kèm đáp án chuẩn mô tả hành vi đúng cần giữ nguyên. Nhờ đó, thí nghiệm RQ2 có thể tách bạch ba kết cục: hệ thống phát hiện đúng thay đổi, phục hồi đúng và tiếp tục hoàn thành kịch bản, hoặc phục hồi sai dẫn đến kết luận đạt giả.

## 2.7. Tổng hợp công nghệ sử dụng trong AgentQA

Bảng 2.4 tổng hợp các công nghệ được sử dụng trong AgentQA và vai trò của từng công nghệ trong hệ thống. Các công nghệ được sử dụng cho các thành phần chính của hệ thống, bao gồm quan sát và ra quyết định, thực thi trên trình duyệt, kiểm chứng và phục hồi, cũng như thu thập dữ liệu phục vụ đo lường và đánh giá.

[[TABLE]]
caption: Bảng 2.4. Công nghệ sử dụng trong AgentQA và vai trò
source: Nhóm thực hiện (theo tài liệu kỹ thuật nội bộ của kho mã)
| Công nghệ | Vai trò trong hệ thống |
|---|---|
| Python 3.12 và công cụ quản lý gói uv | Ngôn ngữ và môi trường phát triển chung, chạy được trên Windows và Linux |
| Pydantic v2 | Định nghĩa các mô hình dữ liệu hợp đồng giữa các mô-đun (quan sát, hành động, bản ghi chạy, assertion, biến thể) |
| Playwright (Python, bất đồng bộ) với Chromium | Thực thi hành động trên trình duyệt, thu thập trạng thái trang |
| SDK OpenAI (tương thích) | Gọi LLM qua API với giao diện thống nhất, hỗ trợ nhiều nhà cung cấp |
| HTTPX và mô hình Jev qua OpenRouter | Gọi mô hình quyết định Jev cho các lựa chọn đóng |
| pytest | Kiểm thử đơn vị và tích hợp, chạy không gọi API thật nhờ mô hình giả lập |
| ruff, import-linter | Kiểm tra chất lượng mã và cưỡng chế ranh giới phụ thuộc giữa các mô-đun |
| GitHub Actions | Tích hợp liên tục: chạy kiểm thử, kiểm tra mã và phụ thuộc trên mỗi thay đổi |
[[/TABLE]]

## 2.8. Kết chương

Chương này đã trình bày các nền tảng lý thuyết và công nghệ của AgentQA: mô hình ngôn ngữ lớn và các hạn chế cần quản trị; tác tử AI theo mô hình ReAct cùng thế hệ computer-use agent; các kỹ thuật quan sát trang web với sự dung hòa giữa văn bản và hình ảnh; mô hình quyết định Jev với ba primitive và kiến trúc cascade; Playwright với hệ thống locator, auto-waiting và ghi vết; cùng các phương pháp sinh assertion, phục hồi locator và đánh giá bằng đột biến giao diện. Những nội dung này là cơ sở trực tiếp để Chương 3 trình bày quá trình phân tích yêu cầu, thiết kế kiến trúc, triển khai hệ thống và thiết kế thực nghiệm trả lời ba câu hỏi nghiên cứu RQ1–RQ3.
