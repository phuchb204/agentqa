# CHƯƠNG 1. BÀI TOÁN KIỂM THỬ WEB TỰ ĐỘNG BẰNG AI AGENT VÀ ĐỀ XUẤT GIẢI PHÁP

Chương này đặt bài toán mà đồ án AgentQA hướng tới giải quyết: kiểm thử đầu-cuối (E2E) cho ứng dụng web bằng AI agent. Chương trình bày bối cảnh và lý do chọn đề tài, phát biểu bài toán cùng các yêu cầu đối với lời giải, khảo sát các nghiên cứu liên quan trên thế giới và tại Việt Nam, từ đó xác định khoảng trống nghiên cứu. Trên cơ sở đó, chương đề xuất hướng giải quyết của đồ án cùng ba câu hỏi nghiên cứu và phạm vi thực hiện.

## 1.1. Đặt vấn đề

Ứng dụng web là một trong những dạng phần mềm được sử dụng rộng rãi nhất hiện nay. Mỗi khi giao diện hoặc logic nghiệp vụ thay đổi, đội ngũ phát triển phải kiểm thử lại các luồng chức năng quan trọng để bảo đảm không phát sinh lỗi hồi quy. Kiểm thử đầu-cuối (End-to-End testing – E2E) mô phỏng hành vi của người dùng thật trên trình duyệt: mở trang, nhập liệu, nhấn nút và quan sát kết quả. Đây là lớp kiểm thử gần với trải nghiệm người dùng nhất và thường được thực hiện thủ công hoặc thông qua các công cụ tự động hóa.

Kiểm thử web là một lĩnh vực nghiên cứu sôi động: khảo sát hệ thống gần đây trên 258 công trình công bố từ năm 2014 đến năm 2025 cho thấy phần lớn nghiên cứu tập trung vào tự động hóa kiểm thử hộp đen, trong đó Selenium là công cụ được đề cập nhiều nhất [7]. Các công cụ tự động hóa E2E phổ biến hiện nay gồm ba thế hệ chính. Dự án Selenium ra đời năm 2004. Selenium WebDriver hoạt động theo giao thức W3C WebDriver qua HTTP và hỗ trợ nhiều ngôn ngữ lập trình [30]. Cypress ra đời sau đó, chạy trực tiếp bên trong trình duyệt nên có tốc độ và khả năng gỡ lỗi tốt, nhưng chủ yếu hỗ trợ JavaScript/TypeScript và không hỗ trợ nhiều tab trực tiếp trong luồng lệnh chính; kiểm thử nhiều tab cần tích hợp bổ sung [23]. Playwright do Microsoft phát hành năm 2020, được xây dựng bởi nhóm tác giả ban đầu của Puppeteer, hỗ trợ nhiều trình duyệt và nhiều ngôn ngữ qua giao thức Playwright; kết nối CDP là lựa chọn riêng cho Chromium [27], [32].

Tuy nhiên, cách tiếp cận truyền thống dựa trên kịch bản (script-based) bộc lộ hai điểm yếu cố hữu. Thứ nhất, kịch bản kiểm thử gắn chặt vào cấu trúc giao diện thông qua các bộ định vị phần tử (locator) như id, XPath hay CSS selector; chỉ cần nhà phát triển đổi id, đổi bố cục hoặc đổi framework giao diện, hàng loạt kịch bản sẽ thất bại dù chức năng vẫn hoạt động đúng. Thứ hai, hiện tượng kiểm thử "lúc đạt lúc không" (flaky test) diễn ra phổ biến: thống kê tại Google cho thấy khoảng 16% số kiểm thử từng có biểu hiện flaky và khoảng 1,5% tổng số lượt chạy trả về kết quả flaky [26]; khảo sát tổng hợp của Parry và cộng sự ghi nhận các con số tương tự ở Google và Microsoft, đồng thời chỉ ra flaky test là rào cản lớn đối với tích hợp liên tục [12]. Hệ quả là chi phí bảo trì bộ kiểm thử tăng cao và độ tin cậy của kết quả kiểm thử bị suy giảm.

Sự phát triển của các mô hình ngôn ngữ lớn (Large Language Model – LLM) mở ra một hướng tiếp cận mới. Thay vì viết kịch bản với từng locator cụ thể, người kiểm thử chỉ cần mô tả mục tiêu bằng ngôn ngữ tự nhiên; một AI agent sẽ quan sát trang, tự quyết định chuỗi hành động và kiểm chứng kết quả. Hướng tiếp cận này được tiếp sức bởi các công trình về agent như ReAct [16] và các sản phẩm computer-use agent như Claude của Anthropic [21] hay mô hình Computer-Using Agent của OpenAI [28]. Tuy vậy, nghiên cứu đánh giá gần đây trên môi trường web thật cho thấy năng lực của các web agent còn cách xa mức sử dụng thực tế: tỉ lệ hoàn thành nhiệm vụ giảm mạnh khi chuyển từ bộ đánh giá tĩnh sang website trực tuyến luôn thay đổi [14]. Bên cạnh đó, mỗi bước ra quyết định của agent tiêu tốn token và thời gian, nên chi phí vận hành là một biến số quan trọng chưa được nghiên cứu đầy đủ trong bối cảnh kiểm thử.

Từ bối cảnh trên, đồ án lựa chọn xây dựng một nền tảng kiểm thử web bằng AI agent có khả năng đo lường được. Nền tảng hướng tới ba mục tiêu: (i) hiểu và thực thi kịch bản kiểm thử mô tả bằng ngôn ngữ tự nhiên; (ii) chống chịu với thay đổi giao diện thông qua cơ chế tự phục hồi có kiểm soát; và (iii) ghi nhận đầy đủ chi phí, độ ổn định để so sánh định lượng giữa các phương án.

[[FIG]]
path: diagrams/week9/h1_1_quy_trinh_kiem_thu.png
caption: Hình 1.1. Vị trí kiểm thử E2E trong quy trình phát triển phần mềm
source: Nhóm thực hiện
[[/FIG]]

## 1.2. Bài toán của đồ án

### 1.2.1. Phát biểu bài toán

Bài toán của đồ án được phát biểu như sau. Đầu vào gồm: (i) địa chỉ trang bắt đầu; (ii) mục tiêu kiểm thử mô tả bằng ngôn ngữ tự nhiên (ví dụ: "Đăng nhập bằng tài khoản demo/demo, sau đó thêm việc 'Mua sữa' vào danh sách"); (iii) danh sách các điều kiện kiểm chứng (assertion) cần đạt; và (iv) ngân sách thực thi gồm số bước tối đa và giới hạn tài nguyên. Đầu ra gồm: (i) kết luận ĐẠT hoặc KHÔNG ĐẠT cho kịch bản; và (ii) bản ghi chi tiết một lần chạy (RunTrace) chứa chuỗi hành động, kết quả từng bước, kết quả assertion, số token, thời gian và phiên bản mô hình, phiên bản prompt.

Về mặt vận hành, hệ thống phải tự chủ động hoàn thành bài toán: từ trạng thái trang hiện tại, agent quan sát giao diện, chọn hành động kế tiếp (điều hướng, nhấn, nhập văn bản hoặc kết thúc), thực thi hành động trên trình duyệt thật và lặp lại cho đến khi đạt mục tiêu, cạn ngân sách hoặc gặp lỗi. Kết quả cuối cùng được xác định bởi tầng kiểm chứng chạy các assertion độc lập với agent, nhằm tránh việc agent "tự kết luận đạt" mà không có bằng chứng trên giao diện.

### 1.2.2. Yêu cầu đối với lời giải

Xuất phát từ bài toán trên, đồ án xác định các yêu cầu sau đối với lời giải:

- **Tính đúng đắn.** Hệ thống phải phát hiện được lỗi giao diện khi kịch bản kiểm thử lẽ ra phải thất bại, đồng thời hạn chế tối đa trường hợp kết luận đạt sai (false pass) không có bằng chứng.
- **Tính ổn định.** Kết quả kiểm thử không được phụ thuộc vào các locator cứng. Khi giao diện thay đổi ở mức độ nhất định (đổi id, đổi nhãn, đổi bố cục nhỏ), hệ thống cần tự tìm lại phần tử đúng và tiếp tục kịch bản, đồng thời hạn chế việc "tự phục hồi sai" (false heal) – tức tương tác nhầm sang phần tử khác và vẫn báo đạt.
- **Chi phí hợp lý.** Mỗi bước ra quyết định tiêu tốn token của mô hình; hệ thống phải hoạt động trong ngân sách cứng về số bước, số token và thời gian, đồng thời cung cấp số liệu chi phí theo từng lần chạy.
- **Khả năng tái lập.** Thí nghiệm phải chạy lại được: phiên bản mô hình và prompt được ghi vết, dữ liệu chạy được lưu trữ, đối tượng kiểm thử được cố định trong môi trường kiểm soát.
- **Khả năng đo lường.** Mọi kết luận của đồ án phải dựa trên số liệu định lượng thu được từ thực nghiệm có đối chứng, không dựa trên cảm nhận chủ quan.
- **Tính khả thi với hạ tầng hiện có.** Nhóm thực hiện không có máy đủ mạnh để chạy mô hình AI cục bộ cho thí nghiệm chính, do đó lời giải phải hoạt động được với mô hình gọi qua API, trên cả môi trường Windows và Linux.

## 1.3. Nghiên cứu liên quan trên thế giới

### 1.3.1. Web agent và các bộ dữ liệu đánh giá

Hướng nghiên cứu "web agent" – tác tử điều khiển trình duyệt theo chỉ dẫn ngôn ngữ tự nhiên – đã hình thành một hệ sinh thái bài toán đánh giá phong phú. Mind2Web [3] là một trong những bộ dữ liệu đầu tiên cho agent tổng quát trên web: bộ dữ liệu gồm các nhiệm vụ trên hàng trăm website thật thuộc nhiều lĩnh vực, kèm giao thức đánh giá theo từng bước; công trình cũng khảo sát khả năng của LLM khi đóng vai trò agent và chỉ ra khoảng cách đáng kể giữa mô hình và yêu cầu thực tế.

WebArena [18] nâng mức độ chân thực bằng môi trường tự vận hành gồm bốn ứng dụng web hoàn chỉnh (thương mại điện tử, diễn đàn, phát triển phần mềm cộng tác, quản trị nội dung) cùng các công cụ bổ trợ. Trên 812 tác vụ đánh giá, agent tốt nhất dựa trên GPT-4 chỉ đạt tỉ lệ thành công đầu-cuối 14,41%, trong khi con số tham chiếu của con người là 78,24% [18]. Kết quả này cho thấy môi trường website thật đặt ra thách thức lớn về lập kế hoạch dài hạn và tương tác chính xác.

WebVoyager [5] chuyển đánh giá sang các website trực tuyến thật. Agent do nhóm tác giả xây dựng sử dụng mô hình đa phương thức (GPT-4V), kết hợp ảnh chụp màn hình với chú thích phần tử theo kỹ thuật Set-of-Mark; nhóm tác giả công bố tỉ lệ thành công khoảng 59,1% và đề xuất giao thức đánh giá tự động dựa trên mô hình đa phương thức. SeeAct [17] phân tích sâu vai trò của bước "căn chỉnh" (grounding) – ánh xạ chỉ dẫn ngôn ngữ sang phần tử giao diện chính xác – và kết luận rằng năng lực thị giác của mô hình chỉ phát huy hiệu quả khi đi kèm chiến lược căn chỉnh phù hợp.

Agent-E [1] tiếp cận theo hướng tối ưu quan sát và kiến trúc: thay vì đưa toàn bộ DOM vào ngữ cảnh, hệ thống "chưng cất" DOM (DOM distillation) để chỉ giữ phần tử liên quan đến nhiệm vụ, đồng thời tách vai trò lập kế hoạch và điều hướng thành hai thành phần phối hợp. Nhóm tác giả công bố tỉ lệ hoàn thành khoảng 73,2% trên bộ đánh giá WebVoyager, cho thấy chất lượng quan sát và kiến trúc agent có ảnh hưởng lớn đến hiệu năng.

Tuy nhiên, kết quả trên các bộ đánh giá tĩnh có thể lạc quan hơn thực tế. Online-Mind2Web [14] đánh giá agent trực tiếp trên website trực tuyến, không dùng bản chụp lưu sẵn, với các nhiệm vụ được cập nhật định kỳ. Nhóm tác giả ghi nhận tỉ lệ thành công của các agent hiện hành giảm mạnh so với công bố trước đó; theo bảng xếp hạng công khai của bộ đánh giá, phần lớn agent chỉ đạt khoảng 30–42% tùy mô hình và khung điều khiển [14]. Kết luận quan trọng của công trình là khoảng cách giữa kết quả nghiên cứu và khả năng sử dụng thực tế vẫn còn lớn, đặc biệt khi giao diện thay đổi liên tục.

[[TABLE]]
caption: Bảng 1.1. Tổng hợp các web agent và bộ dữ liệu đánh giá tiêu biểu
source: Tổng hợp từ [1], [3], [5], [14], [17], [18]
| Công trình | Năm | Môi trường đánh giá | Đóng góp chính | Hạn chế liên quan đến đồ án |
|---|---|---|---|---|
| Mind2Web [3] | 2023 | Hàng trăm website thật, đánh giá theo bước | Bộ dữ liệu và giao thức nền tảng cho agent tổng quát | Tập trung vào năng lực dự đoán hành động, không đo chi phí vận hành |
| WebArena [18] | 2024 | Bốn ứng dụng web tự vận hành, 812 tác vụ | Môi trường tái lập được, thang đo đầu-cuối khắt khe; GPT-4 đạt 14,41% so với người 78,24% | Không hướng tới kiểm thử có assertion; chưa đo chi phí token |
| WebVoyager [5] | 2024 | Website trực tuyến thật | Agent đa phương thức, giao thức đánh giá tự động; khoảng 59,1% theo công bố của nhóm tác giả | Kết quả mang tính tự báo cáo; chưa có cơ chế phục hồi khi UI đổi |
| SeeAct [17] | 2024 | Website thật với ảnh chụp màn hình | Phân tích vai trò của căn chỉnh phần tử trong agent thị giác | Nghiên cứu hành vi agent, không giải quyết quy trình kiểm thử |
| Agent-E [1] | 2024 | WebVoyager | Chưng cất DOM, tách lập kế hoạch và điều hướng; khoảng 73,2% theo công bố của nhóm tác giả | Chưa đo chi phí, chưa đánh giá khả năng phục hồi khi giao diện bị thay đổi |
| Online-Mind2Web [14] | 2025 | Website trực tuyến, cập nhật thường xuyên | Chỉ ra khoảng cách giữa bộ đánh giá tĩnh và thực tế; phần lớn agent chỉ đạt khoảng 30–42% | Là bộ đánh giá năng lực chung, không phải nền tảng kiểm thử |
[[/TABLE]]

Nhìn chung, các công trình trên tập trung trả lời câu hỏi "agent có năng lực đến đâu" trên các bộ nhiệm vụ tổng quát. Bài toán kiểm thử phần mềm đặt ra các ràng buộc khác: kịch bản phải có assertion rõ ràng, kết quả phải kết luận đạt/không đạt một cách có trách nhiệm, chi phí từng lần chạy phải đo được và hệ thống phải chống chịu với thay đổi giao diện – những khía cạnh chưa được các bộ đánh giá đã khảo sát bao phủ đầy đủ.

### 1.3.2. Computer-use agent thương mại và mã nguồn mở

Bên cạnh hướng nghiên cứu, các computer-use agent đã xuất hiện như sản phẩm thương mại. Tháng 10 năm 2024, Anthropic công bố khả năng "computer use" trong Claude 3.5 Sonnet: mô hình nhận ảnh chụp màn hình và trả về hành động chuột, bàn phím để điều khiển máy tính [21]. Tháng 1 năm 2025, OpenAI giới thiệu mô hình Computer-Using Agent (CUA) kết hợp năng lực thị giác của GPT-4o với suy luận được tăng cường học tăng cường (reinforcement learning), vận hành trình duyệt ảo trong sản phẩm Operator [28]. Ở cộng đồng mã nguồn mở, thư viện browser-use cho phép lập trình viên nhanh chóng dựng agent điều khiển trình duyệt bằng LLM [22].

Các sản phẩm này chứng minh tính khả thi của hướng tiếp cận, song còn ba hạn chế khi áp dụng cho kiểm thử: (i) vận hành như dịch vụ đóng, khó can thiệp vào từng bước quyết định để phục vụ nghiên cứu; (ii) chi phí token cao khi quan sát bằng ảnh ở mọi bước; và (iii) không cung cấp khái niệm kịch bản kiểm thử, assertion hay bản ghi đo lường theo chuẩn kiểm thử phần mềm. Đây là khoảng trống mà một nền tảng mã nguồn mở, đo lường được như AgentQA hướng tới.

### 1.3.3. Sinh assertion và phục hồi định vị phần tử

Một nhánh nghiên cứu liên quan trực tiếp đến độ bền của kiểm thử web là sinh và phục hồi locator. Robula+ [8] đề xuất thuật toán sinh XPath bền vững, hạn chế phụ thuộc vào vị trí tuyệt đối của phần tử trong cây DOM. Similo [9] tiếp cận theo hướng tương đồng: khi locator gốc không còn tìm thấy phần tử, thuật toán so sánh nhiều thuộc tính (văn bản, thuộc tính HTML, cấu trúc lân cận, vị trí) giữa phần tử đích và các ứng viên để chọn ra ứng viên có khả năng đúng cao nhất; thực nghiệm trên 48 website cho thấy Similo vượt qua phương pháp cơ sở đa locator. Similo-LLM [10] mở rộng hướng này bằng cách dùng LLM để nâng chất lượng ánh xạ phần tử.

Đáng chú ý, nghiên cứu của Nguyễn, Tô và Diệp [11] tại Trường Đại học Khoa học Tự nhiên – Đại học Quốc gia Thành phố Hồ Chí Minh đề xuất sinh và chọn locator bền vững dựa trên cấu trúc ngữ nghĩa của trang, cho kết quả tốt hơn Selenium IDE và Robula+ trong khả năng định vị đúng phần tử và tránh locator sai. Các kết quả này khẳng định phục hồi locator là bài toán có nền tảng học thuật vững chắc, nhưng phần lớn công trình giả định đầu vào là một locator cũ bị hỏng, chưa gắn với agent ra quyết định theo mục tiêu và chưa đánh giá hệ thống theo tiêu chí "phục hồi sai" (false heal).

[[TABLE]]
caption: Bảng 1.2. Tổng hợp các hướng phục hồi định vị phần tử
source: Tổng hợp từ [8], [9], [10], [11]
| Hướng tiếp cận | Công trình | Ý tưởng chính | Kết quả đáng chú ý |
|---|---|---|---|
| Sinh XPath bền vững | Robula+ [8] | Sinh locator ít phụ thuộc vị trí tuyệt đối trong DOM | Được dùng rộng rãi làm mốc so sánh cho các nghiên cứu sau |
| Tương đồng đa thuộc tính | Similo [9] | So khớp nhiều thuộc tính giữa phần tử đích và ứng viên | Vượt phương pháp cơ sở trên thực nghiệm 48 website |
| Định vị có hỗ trợ LLM | Similo-LLM [10] | Dùng LLM cải thiện ánh xạ phần tử khi UI thay đổi | Cho thấy tiềm năng kết hợp LLM với thuật toán tương đồng |
| Locator theo ngữ nghĩa | Nguyễn và cộng sự [11] | Sinh và chọn locator dựa trên cấu trúc ngữ nghĩa trang | Tốt hơn Selenium IDE và Robula+ về định vị đúng, tránh locator sai |
[[/TABLE]]

### 1.3.4. Độ ổn định của kiểm thử và chi phí bảo trì

Vấn đề ổn định của bộ kiểm thử đã được nghiên cứu từ lâu. Khảo sát của Parry và cộng sự [12] tổng hợp hàng trăm công trình về flaky test, chỉ ra nguyên nhân (bất đồng bộ, phụ thuộc môi trường, thứ tự thực thi, dữ liệu…) và hệ quả (tốn thời gian điều tra, suy giảm niềm tin vào bộ kiểm thử, chặn quy trình tích hợp liên tục). Số liệu công bố từ Google cho thấy mức độ phổ biến của hiện tượng này [26].

Song song đó, cộng đồng nghiên cứu đã xây dựng các phương pháp đánh giá chất lượng bộ kiểm thử E2E thay vì chỉ đếm số lượng. MaewU [15] đề xuất khung phân tích đột biến cho kiểm thử web: thay vì sửa mã nguồn, khung này tạo các đột biến trên DOM động trong trình duyệt theo 16 toán tử, mô phỏng chín nhóm lỗi giao diện được rút ra từ phân tích 250 báo cáo lỗi thực tế, từ đó đo mức độ "đủ" của bộ kiểm thử trong việc phát hiện thay đổi. Nghiên cứu đột biến nói chung cũng có nền tảng lý thuyết hoàn chỉnh từ khảo sát của Jia và Harman [6]. Hướng tiếp cận này rất gần với ý tưởng của đồ án: dùng đột biến giao diện có kiểm soát làm "đáp án chuẩn" để đo năng lực phòng vệ của hệ thống kiểm thử. Tuy nhiên, MaewU hướng tới đánh giá bộ kiểm thử viết tay, chưa xét đến hệ thống do AI agent vận hành và chưa gắn với bài toán tối ưu chi phí token.

Tổng hợp từ §1.3.1 đến §1.3.4, có thể thấy một khoảng trống nghiên cứu rõ ràng: các công trình được khảo sát chưa đồng thời bao phủ đầy đủ (i) quan sát tiết kiệm chi phí, (ii) cơ chế phục hồi được đo lường bằng đột biến có đáp án chuẩn, và (iii) hạ tầng đo lường tái lập được về token, thời gian và độ ổn định. Đây chính là định vị của đồ án AgentQA.

## 1.4. Nghiên cứu và thực tiễn tại Việt Nam

### 1.4.1. Nghiên cứu học thuật

Ở góc độ học thuật, nghiên cứu Việt Nam về kiểm thử web tự động đã có đóng góp được công bố quốc tế. Tiêu biểu là công trình của nhóm tác giả Trường Đại học Khoa học Tự nhiên – Đại học Quốc gia Thành phố Hồ Chí Minh về sinh và chọn locator bền vững cho kiểm thử web tự động [11] đã phân tích ở §1.3.3. Tuy nhiên, phần lớn hoạt động học thuật trong nước trong lĩnh vực này vẫn tập trung vào việc ứng dụng và đánh giá các công cụ sẵn có: nhiều đồ án tốt nghiệp chọn đề tài kiểm thử ứng dụng web bằng Selenium và xây dựng kịch bản cho một vài ứng dụng cụ thể [19]. Cộng đồng kiểm thử trong nước cũng đã quan tâm đến các công cụ thế hệ mới; chẳng hạn, Playwright được giới thiệu rộng rãi trên các trang chia sẻ kiến thức kỹ thuật tiếng Việt [32]. Về định hướng chính sách, Chiến lược quốc gia về nghiên cứu, phát triển và ứng dụng trí tuệ nhân tạo đến năm 2030 đặt AI là công nghệ nền tảng, tạo môi trường thuận lợi cho các đề tài ứng dụng AI vào quy trình phát triển phần mềm [20]. Nhìn chung, hướng nghiên cứu dùng AI agent để kiểm thử web vẫn còn ít công trình trong nước; đồ án hướng tới đóng góp một hệ thống mã nguồn mở kèm thực nghiệm định lượng cho hướng này.

### 1.4.2. Công cụ và dịch vụ công nghiệp

Ở góc độ công nghiệp, Việt Nam có một số sản phẩm và dịch vụ kiểm thử phần mềm có yếu tố AI. Katalon – sản phẩm của KMS Technology (Thành phố Hồ Chí Minh) – cung cấp tính năng tự phục hồi locator cho bộ kiểm thử, cho phép kịch bản tiếp tục chạy khi giao diện thay đổi nhỏ [25]. FPT Software có hệ sinh thái kiểm thử tự động akaAT, từng được hãng nghiên cứu Forrester đánh giá là nhà cung cấp đáng chú ý trong báo cáo về dịch vụ kiểm thử và tự động hóa liên tục năm 2023 [24]. TMA Solutions cũng công bố các phân tích về ảnh hưởng của AI đến tương lai kiểm thử tự động [31]. Các giải pháp này chứng minh nhu cầu thị trường đối với kiểm thử tự động thông minh, song các tài liệu được khảo sát chưa cung cấp đủ mã thuật toán và dữ liệu theo từng bước để nhóm tái lập độc lập một phép so sánh như RQ1–RQ3. Đây là lý do đồ án chọn hướng xây dựng nền tảng mã nguồn mở, nơi mọi bước quyết định và số liệu đều được ghi vết.

## 1.5. Đề xuất hướng giải quyết của đồ án

### 1.5.1. Kiến trúc giải pháp tổng thể

Đồ án xây dựng AgentQA – nền tảng kiểm thử web bằng AI agent theo kiến trúc modular monolith năm lớp như Hình 1.2:

- **Lớp hợp đồng (Contracts).** Mô hình Pydantic v2 dùng chung (ca kiểm thử, ảnh chụp quan sát, hành động, kết quả bước, assertion, bản ghi lần chạy, sự kiện, vật chứng) cùng các port giao tiếp (đọc trang, hành động, danh tính, kiểm chứng, mô hình sinh, mô hình quyết định, sự kiện, vật chứng, ngân sách). Contracts là nguồn sự thật cho validation, không chứa quy tắc nghiệp vụ của client.
- **Lớp mô hình (Models).** Hai adapter gọi mô hình qua API: LLM qua OpenCode Go Chat Completions (mặc định `deepseek-v4.1-flash`) và Jev qua OpenCode Zen System One (mặc định `jev-1.13-free`); cặp dự phòng qua Command Code. Mỗi lượt gọi ghi receipt gồm backend, phiên bản prompt/câu hỏi, token, chi phí và nguyên nhân escalation.
- **Lớp agent.** Vòng lặp quan sát – quyết định – hành động trên trình duyệt thật: quan sát semantic/hybrid/vision-first theo profile versioned, chính sách LLM thuần hoặc cascade Jev–LLM, thực thi qua port trình duyệt, replay và phục hồi định vị có kiểm soát.
- **Lớp kiểm chứng (Verify).** Thực thi assertion độc lập với agent, phân biệt kết quả nghiệp vụ với trạng thái thực thi và chất lượng bằng chứng; verdict qua cổng gate; không cho agent tự tuyên bố đạt.
- **Lớp nền tảng (Platform).** API nhận run, worker thực thi, browser supervisor giám sát phiên trình duyệt, scheduler xếp lịch, evaluator chấm; PostgreSQL là nguồn sự thật cho revision, quyền, run, queue và ledger; vật chứng lớn lưu ở artifact store riêng; giao diện web quản trị workspace, ca kiểm thử, lượt chạy và thí nghiệm; CLI/CI dùng chung engine với web.

[[FIG]]
path: diagrams/week9/h1_2_kien_truc_moi.png
caption: Hình 1.2. Kiến trúc giải pháp AgentQA
source: Nhóm thực hiện (theo docs/architecture.md)
[[/FIG]]

Đối tượng kiểm thử là ba ứng dụng benchmark do nhóm vận hành (`taskboard`, `shopflow`, `canvasdesk`) kèm hệ đột biến giao diện có ground truth và oracle chấm độc lập. Cách chọn này giữ thí nghiệm tái lập được và không phụ thuộc website bên ngoài.

### 1.5.2. Ba câu hỏi nghiên cứu và phạm vi thực hiện

Ba câu hỏi nghiên cứu giữ nguyên theo `docs/research-questions.md`:

- **RQ1 – Quan sát hybrid so với vision-first.** Với cùng bộ kịch bản, hybrid tiết kiệm token, chi phí và thời gian đến mức nào so với vision-first trong khi duy trì tỉ lệ hoàn thành và chất lượng kiểm chứng.
- **RQ2 – Hiệu quả tự phục hồi trên giao diện đột biến.** Khi giao diện thay đổi có kiểm soát, hệ thống phát hiện và phục hồi định vị đúng đến mức nào, đồng thời hạn chế phục hồi sai và kết luận đạt sai.
- **RQ3 – Độ ổn định và chi phí so với baseline.** So với kịch bản tĩnh, agent và replay có/không phục hồi đạt độ ổn định, thời gian, chi phí và khả năng tái lập ra sao.

Phạm vi thực hiện gồm: ba benchmark app trên; ma trận thí nghiệm RQ1–RQ3 chạy theo manifest versioned; chấm bằng oracle độc lập, tách khỏi assertion của sản phẩm. Ngoài phạm vi gồm: vận hành SaaS công khai, phân quyền đa tổ chức phức tạp, huấn luyện mô hình cục bộ và suy diễn chi phí từ gói miễn phí thành chi phí bằng không.

### 1.5.3. Điểm khác biệt so với các nghiên cứu liên quan

So với các nghiên cứu đã khảo sát, hướng giải quyết của đồ án có sáu điểm khác biệt:

1. **Quan sát theo profile versioned.** Thay ngân sách cứng 8 KB của bản đầu bằng ba chế độ semantic/hybrid/vision-first có quy tắc dùng ảnh rõ ràng, kiểm soát tài nguyên theo nhu cầu vận hành và ghi nhận mọi cắt giảm.
2. **Cascade Jev–LLM có guard và hiệu chuẩn.** Bên cạnh chính sách LLM thuần làm đối chứng, cascade dùng guard (confidence, p_max, margin, progress_stop) và biên hiệu chuẩn, leo thang minh bạch thay vì ngưỡng cố định.
3. **Kiểm chứng tách khỏi quyết định.** Verdict và gate độc lập với policy hành động; oracle đánh giá tách khỏi assertion sản phẩm nên đo được cả thiếu sót của assertion.
4. **Phục hồi đo lường được.** Mọi phát hiện, ứng viên, lựa chọn/từ chối, kiểm tra và kết quả đều ghi vết; đo phát hiện đúng/sai, phục hồi đúng/sai, từ chối và false pass trên biến thể có ground truth.
5. **Nền tảng tái lập.** Mọi lần chạy ghi cấu hình, phiên bản ứng dụng/bộ ca/biến thể/code/model/prompt, dữ liệu từng bước và từng lượt gọi mô hình; thí nghiệm chạy theo manifest, bundle có digest, recompute đối chiếu được.
6. **Điều phối bền vững.** API, worker, supervisor, scheduler và evaluator tách tiến trình; hàng đợi, lease/fence, sự kiện và artifact store bảo đảm crash an toàn và mở rộng worker độc lập.

## 1.6. Kết chương

Chương này đã đặt bài toán kiểm thử web tự động bằng AI agent và chỉ ra các yêu cầu về tính đúng đắn, ổn định, chi phí, khả năng tái lập và khả năng đo lường đối với lời giải. Qua khảo sát các nghiên cứu liên quan trên thế giới và tại Việt Nam, chương đã xác định khoảng trống nghiên cứu: thiếu một nền tảng kiểm thử agent kết hợp quan sát tiết kiệm chi phí, phục hồi locator đo lường được và hạ tầng thực nghiệm tái lập. Trên cơ sở đó, chương đề xuất kiến trúc giải pháp AgentQA cùng ba câu hỏi nghiên cứu RQ1–RQ3. Các khái niệm và công nghệ của kiến trúc đề xuất sẽ được trình bày chi tiết trong Chương 2, làm cơ sở cho phần phân tích, thiết kế và triển khai ở Chương 3.
