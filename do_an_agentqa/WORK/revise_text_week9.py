from pathlib import Path
import re,json,importlib.util
W=Path(__file__).resolve().parent
ARCH=W/'archive_week8'
def replace_paragraph(s,prefix,new):
    pat=re.compile(r'^'+re.escape(prefix)+r'.*$',re.M)
    s,n=pat.subn(lambda _:new,s)
    if n!=1:raise ValueError((prefix,n))
    return s

for f in ['03_MO_DAU.md','03_CHUONG_1.md','03_CHUONG_2.md','03_CHUONG_3.md','03_KET_LUAN.md']:
    s=(ARCH/f).read_text(encoding='utf-8-sig')
    if f=='03_CHUONG_1.md':
        s=s.replace('Selenium WebDriver ra đời năm 2004, hoạt động','Dự án Selenium ra đời năm 2004. Selenium WebDriver hoạt động')
        s=s.replace('bị giới hạn trong một tab trình duyệt','không hỗ trợ nhiều tab trực tiếp trong luồng lệnh chính; kiểm thử nhiều tab cần tích hợp bổ sung')
        s=s.replace('điều khiển trình duyệt qua Chrome DevTools Protocol bằng kết nối WebSocket và hỗ trợ nhiều trình duyệt lẫn nhiều ngôn ngữ','hỗ trợ nhiều trình duyệt và nhiều ngôn ngữ qua giao thức Playwright; kết nối CDP là lựa chọn riêng cho Chromium')
        s=s.replace('chưa có một nền tảng kiểm thử web bằng AI agent kết hợp đồng thời','các công trình được khảo sát chưa đồng thời bao phủ đầy đủ')
        s=s.replace('những khía cạnh chưa được các bộ đánh giá trên bao phủ đầy đủ','những khía cạnh chưa được các bộ đánh giá đã khảo sát bao phủ đầy đủ')
        s=s.replace('song đều là sản phẩm đóng hoặc dịch vụ thương mại: người dùng khó can thiệp vào thuật toán bên trong, khó tái lập thí nghiệm và không có số liệu chi phí chi tiết theo từng bước','song các tài liệu được khảo sát chưa cung cấp đủ mã thuật toán và dữ liệu theo từng bước để nhóm tái lập độc lập một phép so sánh như RQ1–RQ3')
    if f=='03_CHUONG_2.md':
        s=s.replace('Cypress không phù hợp với yêu cầu điều khiển đa trình duyệt và tích hợp Python của hệ thống','Cypress có hỗ trợ nhiều họ trình duyệt nhưng không cung cấp API Python như yêu cầu tích hợp của hệ thống')
        s=s.replace('Playwright điều khiển các bản trình duyệt Chromium, Firefox và WebKit (nhân của Safari) qua các giao thức riêng: với Chromium là Chrome DevTools Protocol (CDP), với Firefox và WebKit là giao thức tương ứng do nhóm tự phát triển.','Playwright hỗ trợ Chromium, Firefox và WebKit bằng các bản trình duyệt được công cụ quản lý. API kết nối Playwright dùng giao thức riêng; API connect_over_cdp chỉ hỗ trợ Chromium và có mức tương thích thấp hơn kết nối Playwright gốc.')
        s=s.replace('Giao thức riêng/CDP qua WebSocket','Giao thức Playwright; CDP tùy chọn cho Chromium')
        s=s.replace('| Đa tab, đa ngữ cảnh | Có | Hạn chế | Có |','| Đa tab, đa ngữ cảnh | Có | Cần tích hợp bổ sung cho nhiều tab | Có |')
        s=s.replace('và bị giới hạn trong một tab trình duyệt','và cần tích hợp bổ sung khi kiểm thử nhiều tab')
    if f=='03_CHUONG_3.md':
        s=replace_paragraph(s,'Chương này trình bày','Chương này trình bày yêu cầu, mô hình phân tích, mô hình thiết kế và kết quả triển khai AgentQA. Bảy ca sử dụng được mô tả bằng kịch bản và biểu đồ lớp, hoạt động; ba mô-đun UC-02, UC-04, UC-05 được trình bày thêm bằng ca sử dụng chi tiết, trạng thái, giao tiếp và tuần tự thiết kế. Số liệu thực nghiệm và ảnh chụp giao diện tập trung ở mục 3.5. Các mô hình được xây dựng theo quy trình trong tài liệu môn học [34].')
        s=replace_paragraph(s,'Nền tảng phục vụ hai nhóm','Nền tảng phục vụ người kiểm thử và kỹ sư nền tảng/nhà nghiên cứu. Kỹ sư có thể thực hiện các chức năng của người kiểm thử và có thêm quyền cấu hình, đánh giá biến thể, quản trị thí nghiệm. Ứng dụng benchmark và provider mô hình là hai hệ thống ngoài tương tác với nền tảng. Cơ sở dữ liệu và kho vật chứng thuộc phạm vi AgentQA, không được xem là tác nhân ngoài. Hình 3.1 và Bảng 3.3 mô tả bảy ca sử dụng chính cùng người phụ trách.')
        s=s.replace('Người kiểm thử; lưu trữ','Người kiểm thử').replace('Kỹ sư/nhà nghiên cứu; lưu trữ','Kỹ sư/nhà nghiên cứu')
        s=replace_paragraph(s,'Hình 3.3 là','Hình 3.3 là mô hình dữ liệu khái niệm dùng chung: TestCase có các Revision; Run tham chiếu Revision bất biến, có bản ghi RunTrace, Evidence và HealingRecord; Manifest tổ chức thí nghiệm, Bundle lưu dữ liệu xuất. Các lớp giao diện và xử lý xuất hiện trong từng biểu đồ mô-đun ở mục 3.3; chúng không nhất thiết thuộc biểu đồ thực thể tổng thể.')
        s=replace_paragraph(s,'Lớp thực thể pha thiết kế','Hình 3.3a bổ sung định danh UUID và kiểu dữ liệu cho mô hình thực thể. Composition chỉ dùng khi thành phần phụ thuộc vòng đời của đối tượng chứa; những tham chiếu độc lập giữ association. Hình 3.3b là lược đồ CSDL thiết kế rút gọn, không phải toàn bộ lược đồ triển khai: tblTestCase → tblRevision → tblRun; tblRun liên kết tblRunTrace và tblHealing. Khóa ngoại có kiểu UUID và chỉ rõ quan hệ một–nhiều; các bảng triển khai thực tế được quản lý bằng SQLAlchemy và Alembic [35].')
        s=replace_paragraph(s,'RunService quản trị vòng đời','Trong mã triển khai, RunService.submit(request: SubmitRequest) trả SubmitOutcome sau khi giao dịch tiếp nhận được hoàn tất; RunWorker.run_once() trả WorkerSummary hoặc None nếu không có việc, còn run_until_idle(max_jobs: int = 10) trả danh sách WorkerSummary [35]. Trạng thái thực thi ExecutionStatus, kết luận Verdict và GateResult là ba chiều riêng biệt: succeeded không đồng nghĩa với gate passed. Hình 3.4 mô tả các chuyển trạng thái chính; các trạng thái cuối gồm succeeded, failed, error, inconclusive, cancelled và skipped. Kiểm chứng và áp gate thuộc quá trình hoàn tất; chúng không phải các giá trị trạng thái leased/verifying trong enum ExecutionStatus.')
        s=replace_paragraph(s,'Mỗi ca dưới đây','Mỗi ca dưới đây gồm tiền/hậu điều kiện, kịch bản chuẩn, ngoại lệ, lớp phân tích và hoạt động. Các lớp GD, DAO và phương thức tiếng Việt là giả định thiết kế nhằm phân bổ trách nhiệm theo giáo trình; chúng không khẳng định có lớp Python cùng tên. Những tên đã kiểm chứng trực tiếp trong mã gồm RunService.submit, RunWorker.run_once, AgentRunner.run và IdentityPort.resolve/rank [35]. Các view lớp trong cùng mô-đun dùng chung chữ ký; lời gọi trong sơ đồ tương tác phải trùng phương thức của lớp nhận. Kiểu tham số và kiểu trả về được ghi đầy đủ, kể cả None khi không trả dữ liệu.')
        # DTOs make input/output explicit without unreadably long scalar parameter lists.
        intro='''

Các tham số dạng đối tượng gom các trường liên quan; ký hiệu [] là danh sách, UUID là định danh và None là không trả dữ liệu. SubmitRequest trong mã bao gồm workspace_id, principal_id, actor, idempotency_key; danh sách case_revision_ids hoặc suite_revision_id; environment_revision_id, policy, observation_mode, budgets, cache_profile, gate_profile và provided_capabilities. SubmitOutcome trả run_id, snapshot_digest, created, blocked, blocked_reasons, planned_executions và status [35]. Các kiểu dưới đây là hợp đồng mô hình thiết kế cho những mô-đun còn lại.

[[TABLE]]
caption: Bảng 3.5a. Hợp đồng đầu vào và đầu ra trong mô hình thiết kế
| Kiểu | Các trường hoặc ý nghĩa |
|---|---|
| CaseContent / ValidationResult | Nội dung DSL của ca; kết quả kiểm tra gồm valid và danh sách errors |
| PolicyConfig | profileId, routeId, confidenceMin, pMaxMin, marginMin, observationMode |
| MutationRequest / Mutation | app, operator, seed; biến thể trả về có id và groundTruth |
| HealingRequest / HealingResult | mutationId, runId, descriptor, contextKey; kết quả có status, candidate, guardChecks, postcondition, evidence |
| GateInput / GateResult | profile, verdict, healed, healingAllowed; kết quả passed, refused hoặc error |
| Bundle / Metrics | Dữ liệu slot, manifest và digest; chỉ số sản phẩm/oracle, số lượng mẫu, usage và so sánh |
[[/TABLE]]
'''
        marker='### 3.3.1.';pos=s.index(marker);s=s[:pos]+intro+'\n'+s[pos:]
        replacements={
          'Lớp (Hình 3.5):':'Lớp (Hình 3.5): GDChinh mở GDSoanCa; Validator.kiemTra(content: CaseContent): ValidationResult kiểm tra dữ liệu. Revision.luu(content: CaseContent): Revision lưu bản nháp và Revision.promote(id: UUID): Revision chuyển bản hợp lệ sang ready. Kiểm tra và promote là hai bước riêng.',
          'Kịch bản chuẩn (tiền: ca đã promote;':'Kịch bản chuẩn (tiền: revision ready và có quyền chạy; hậu: tiếp nhận run, sau đó có kết quả khi worker hoàn tất): 1) Nhập SubmitRequest; 2) RunService.submit(request) kiểm tra quyền, revision và tính lặp an toàn, rồi ghi snapshot/hàng đợi; 3) Trả SubmitOutcome với mã run, chưa phải verdict; 4) Worker nhận việc và thực thi; 5) Kiểm chứng độc lập, áp gate và lưu trace; 6) Người dùng đọc kết quả. Ngoại lệ: yêu cầu không hợp lệ hoặc xung đột khóa lặp → báo lỗi; thiếu tài nguyên → blocked; hết ngân sách → kết thúc theo kết quả thực thi và bằng chứng thực tế.',
          'Lớp (Hình 3.7):':'Lớp (Hình 3.7): GDChayCa gọi RunService.submit(request: SubmitRequest): SubmitOutcome. RunWorker.run_once(): WorkerSummary hoặc None điều phối AgentRunner.run(): AgentRunOutcome; Verifier.danhGia(request: CheckpointRequest): AssertionResult[] kiểm tra assertion, Gate.apCong(input: GateInput): GateResult áp cổng và TraceStore.luu(trace: RunTrace): None lưu bản ghi. Các phương thức Verifier, Gate và TraceStore là hợp đồng mô hình thiết kế.',
          'Hoạt động (Hình 3.8):':'Hoạt động (Hình 3.8) phân biệt tiếp nhận với thực thi nền: submit → kiểm tra yêu cầu → worker điều phối vòng lặp agent → đánh giá assertion → áp gate → lưu trace. Nhánh yêu cầu bị từ chối kết thúc trước khi worker chạy. Trong triển khai, AgentRunner được gọi bên trong điều phối worker; hình diễn tả các trách nhiệm trong luồng, không phải worker gọi agent hai lần.',
          'Chi tiết UC-02 (Hình 3.8a):':'Chi tiết UC-02 (Hình 3.8a) phân rã chọn tham số, gửi yêu cầu và đọc kết luận. Hình 3.8b mô tả trạng thái giao diện của kịch bản, khác với enum thực thi ở Hình 3.4. Hình 3.8c thể hiện phương thức xử lý trong mô hình phân tích. Hình 3.8d–e minh họa riêng giao dịch tiếp nhận qua RunDAO: kiểm tra yêu cầu, gán dữ liệu cho Run, lưu run cùng việc xếp hàng trong một giao dịch rồi trả SubmitOutcome. Đây là giả định thiết kế DAO; trong mã, trách nhiệm giao dịch nằm ở RunService._submit_transaction. Lời gọi ganDuLieu(request) thực hiện trước phản hồi None; luu(run) thực hiện trước khi trả outcome. Worker và việc lấy verdict diễn ra sau giao dịch này, theo Hình 3.8.',
          'Lớp (Hình 3.9):':'Lớp (Hình 3.9): GDBanGhi.xem(runId: UUID): RunTrace nạp bản ghi; Evidence.doc(ref: String): Evidence và ArtifactStore.docVatChung(ref: String): Bytes hoặc None phục vụ đọc bằng chứng. UC này chỉ đọc, không gọi hàm ghi vật chứng.',
          'Lớp (Hình 3.11):':'Lớp (Hình 3.11): GDCauHinh.luu(config: PolicyConfig): PolicyProfile nhận cấu hình; RouteModel.kiemTra(routeId: UUID): Boolean kiểm route; PolicyProfile.capNhat(config: PolicyConfig): None gán giá trị và kiemTra(): ValidationResult kiểm các ngưỡng trước lưu. Việc lưu cấu hình không kích hoạt AgentRunner.run().',
          'Chi tiết UC-04 (Hình 3.12a):':'Chi tiết UC-04 ở Hình 3.12a–c phân biệt chọn route, cập nhật và kiểm tra profile. Trong thiết kế Hình 3.12d–e, GDCauHinh gọi PolicyDAO.luuCauHinh(config: PolicyConfig): PolicyProfile; DAO gọi capNhat(config), rồi kiemTra() trên PolicyProfile. Với cấu hình hợp lệ, DAO thực hiện luu(profile: PolicyProfile): UUID trước khi trả profile. Nhánh lỗi trả thông báo và không lưu; hình tuần tự mô tả kịch bản chuẩn hợp lệ. Đọc getNguong(id) không được dùng thay thao tác lưu.',
          'Lớp (Hình 3.13):':'Lớp (Hình 3.13): GDBienThe.sinh(request: MutationRequest): Mutation tạo biến thể có đáp án chuẩn. Healer.phucHoi(request: HealingRequest): HealingResult tổng hợp tìm ứng viên, kiểm tra an toàn và kết quả chạy; IdentityPort.resolve(descriptor: TargetDescriptor, context_key: String): CandidateProof[] và rank(candidates: CandidateProof[], descriptor: TargetDescriptor): CandidateProof[] là hợp đồng đã có trong mã. Oracle.kiemTra(trace: RunTrace, truth: OracleSpec): OracleResult chấm độc lập theo mô hình thiết kế.',
          'Hoạt động (Hình 3.14):':'Hoạt động (Hình 3.14): tạo biến thể → kiểm tra đầu vào → đánh giá phục hồi → oracle chấm. Healer chỉ chọn ứng viên khi các guard và hậu điều kiện đạt; HealingResult ghi rõ phục hồi hoặc từ chối. Từ chối là một kết quả hợp lệ của đánh giá, không tự chuyển thành pass.',
          'Chi tiết UC-05 (Hình 3.14a):':'Chi tiết UC-05 (Hình 3.14a) gồm sinh biến thể, chạy đánh giá và chấm oracle bắt buộc. Hình 3.14b–c mô tả trạng thái và tương tác phân tích; Healer tạo result trước khi HealingRecord nhận dữ liệu. Hình 3.14d–e minh họa tiểu luồng lưu kết quả đã đánh giá: ghiHeal(result: HealingResult): UUID → ganDuLieu(result) → kiemTra(): ValidationResult → luu(record): UUID → trả id. Sơ đồ không dùng thao tác ghi thay cho quá trình sinh biến thể hay chạy phục hồi. Nhánh kiểm tra lỗi không ghi CSDL.',
          'Lớp (Hình 3.15):':'Lớp (Hình 3.15): Manifest.kiemTra(): ValidationResult kiểm đặc tả; Scheduler.lapLich(manifest: Manifest): Slot[] lập ma trận; MatrixRun.chay(manifest: Manifest): Bundle thực hiện các slot và thu bundle. Các phương thức này là hợp đồng phân tích của chức năng thí nghiệm.',
          'Lớp (Hình 3.17):':'Lớp (Hình 3.17): Bundle.kiemTraDigest(): Boolean kiểm tính toàn vẹn; Scoring.tinhDiem(bundle: Bundle): Metrics tính lại chỉ số; Oracle.kiemTra(trace: RunTrace, truth: OracleSpec): OracleResult kiểm kết quả nghiệp vụ. Đầu ra so sánh phải giữ riêng chỉ số sản phẩm và oracle.',
          'Điều kiện để số §3.5':'Các số liệu ở mục 3.5 được đối chiếu với metrics.json và slot-summary.json của bundle được nêu ở tài liệu tham khảo [36]; ảnh Hình 3.25 minh họa màn hình so sánh. Đối chiếu file lưu không thay thế một lượt chạy live mới.',
          'Minh chứng: 158 file':'Minh chứng: bộ kiểm thử offline dùng fake/stub và giao diện Hình 3.19; số 158 file kiểm thử là thống kê tại mốc khảo sát mã nguồn ban đầu, không phải số ca kiểm thử hoặc minh chứng riêng cho UC-01.',
        }
        for p,n in replacements.items():s=replace_paragraph(s,p,n)
        # Remove the second copy of UC-07 activity accidentally placed in deployment.
        blocks=list(re.finditer(r'\[\[FIG\]\]\s*path: diagrams/png/h3_uc07_act.png.*?\[\[/FIG\]\]',s,re.S))
        if len(blocks)!=2:raise ValueError('expected duplicate UC07')
        b=blocks[-1];s=s[:b.start()]+s[b.end():]
        s=s.replace('(người dùng và AgentQA)','(luồng xử lý chức năng)')
        s=s.replace('158 file kiểm thử)','158 file kiểm thử tại mốc khảo sát ban đầu)')
        s=s.replace('Triển khai (Hình 3.2a): máy dev chứa mã nguồn; máy chủ chứa API + Worker; máy CSDL chứa PostgreSQL.','Hình 3.2a là giả định bố trí triển khai rút gọn: máy phát triển chứa mã nguồn, máy chủ ứng dụng chứa API và worker, máy CSDL chứa PostgreSQL. Các vai trò có thể cùng chạy trên một máy ở môi trường phát triển; hình không khẳng định hệ thống đã được triển khai trên ba máy vật lý riêng.')
        s=s.replace('Hình 3.3b là lược đồ CSDL thiết kế rút gọn, không phải toàn bộ lược đồ triển khai:','Hình 3.3b là lược đồ CSDL thiết kế rút gọn cho một ca trong một lượt chạy; suite và execution chi tiết nằm ngoài view. Đây không phải toàn bộ lược đồ triển khai:')
        s=s.replace('Hoạt động (Hình 3.12): Mở giao diện → Chọn profile → Chọn route → Lưu → Kết thúc.','Hoạt động (Hình 3.12): nhận cấu hình → kiểm route → cập nhật profile → kiểm các ngưỡng → lưu. Route hoặc profile không hợp lệ đều đi tới thông báo lỗi; chỉ nhánh hợp lệ mới gọi PolicyDAO.luu(profile): UUID.')
        s=s.replace('Hoạt động (Hình 3.14): tạo biến thể → kiểm tra đầu vào → đánh giá phục hồi → oracle chấm.','Hoạt động (Hình 3.14): tạo biến thể → kiểm tra đầu vào → đánh giá phục hồi → oracle chấm → HealingDAO.ghiHeal(result) lưu kết quả.')
        s=s.replace('Hoạt động (Hình 3.18): Mở giao diện → Chọn bundle → So sánh → Recompute → Kết thúc.','Hoạt động (Hình 3.18): nhận bundle → kiểm digest → Scoring.tinhDiem(bundle) tính lại chỉ số → GDPhanTich.soSanh(old: Metrics, new: Metrics): Comparison đối chiếu với kết quả lưu. Digest sai kết thúc ở nhánh báo lỗi.')
        s=s.replace('caption: Bảng 3.11. Kết quả RQ3 và hiệu chuẩn','caption: Bảng 3.11. Kết quả RQ3')
        s=s.replace('Hình 3.2 mô tả kiến trúc tổng thể và quan hệ phụ thuộc giữa các lớp.','Hình 3.2 mô tả rút gọn các khối giao diện, API, worker và lưu trữ. Liên hệ API–worker là điều phối qua hàng đợi bền hóa, không phải thực thi trình duyệt ngay trong request HTTP.')
        s=s.replace('Phân slot ngẫu nhiên','Lập slot theo manifest và seed').replace('slot lỗi hạ tầng → blocked, tách khỏi mẫu','slot lỗi hạ tầng → ghi blocked/error đúng trạng thái, công bố riêng mẫu số; không loại bỏ âm thầm')
        s=replace_paragraph(s,'Bundle `rq1-commandcode`','Bundle RQ1 v3 gồm 50 slot, 25 slot mỗi nhánh và 468 lượt gọi mô hình. Tỉ lệ đạt của sản phẩm là 7/25 = 0,28 ở hybrid và 6/25 = 0,24 ở vision-first, chênh lệch thô 0,04. Oracle chấm thành công lần lượt 16/25 = 0,64 và 19/25 = 0,76 [36]. Hai loại chỉ số không được đồng nhất. File phân tích lưu estimate 0,2, CI 95% [0,0; 0,6], p = 0,6498 trên 5 cặp oracle; đây không phải khoảng tin cậy của chênh lệch tỉ lệ đạt sản phẩm. Hàm _pairs_for_arm chỉ dùng khóa (case_key, variant_token, data_row), nên các lượt lặp cùng khóa ghi đè lên nhau; kết quả 5 cặp không đại diện cho đủ 25 slot mỗi nhánh [35]. Vì vậy báo cáo giữ thống kê này để truy vết, chưa dùng nó để kết luận tương đương hoặc không kém hơn. Bảng 3.9 và Hình 3.26 trình bày số đếm toàn bộ slot.')
        s=re.sub(r'(caption: Bảng 3\.9\..*?\n).*?\[\[/TABLE\]\]',r'\1'+'''source: metrics.json RQ1 v3
| Nhánh | Slot | Sản phẩm đạt | Oracle thành công | Lượt gọi |
|---|---|---|---|---|
| agent_llm_hybrid | 25 | 7/25 (0,28) | 16/25 (0,64) | 222 |
| agent_llm_vision_first | 25 | 6/25 (0,24) | 19/25 (0,76) | 246 |
| Tổng | 50 | Chênh lệch thô 0,04 | Chênh lệch thô −0,12 | 468 |
[[/TABLE]]''',s,flags=re.S)
        s=s.replace('Kết quả RQ1: tỉ lệ hoàn thành hybrid so với vision-first kèm khoảng bất định','Kết quả RQ1: tỉ lệ đạt sản phẩm và thành công theo oracle')
        s=replace_paragraph(s,'Bundle `rq2-commandcode`','Bundle RQ2 v3 có 60 slot chia đều bốn nhánh, mỗi nhánh 15 slot, tổng cộng 15 lượt gọi mô hình và không có slot blocked/error [36]. Ba nhánh có phục hồi là healing_go_llm, heuristic_ranker và jev_cascade: mỗi nhánh có 10 lần thử phục hồi, gồm 5 phục hồi đúng, 5 từ chối và 0 phục hồi sai. strict_replay là đối chứng không phục hồi, nên không có mẫu số lần thử phục hồi. Với ca twins, tổng bốn nhánh có 20/20 slot từ chối, tương ứng 5/5 ở từng nhánh. Riêng jev_cascade gọi mô hình 5 lần trên 5 slot twins trước khi từ chối; điều này xác nhận đã có leo thang nhưng không tạo kết luận đạt thiếu căn cứ.')
        s=re.sub(r'(caption: Bảng 3\.10\..*?\n).*?\[\[/TABLE\]\]',r'\1'+'''source: metrics.json và slot-summary.json RQ2 v3
| Nhánh | Slot | Lần thử phục hồi | Đúng / từ chối / sai | Lượt gọi |
|---|---|---|---|---|
| healing_go_llm | 15 | 10 | 5 / 5 / 0 | 10 |
| heuristic_ranker | 15 | 10 | 5 / 5 / 0 | 0 |
| jev_cascade | 15 | 10 | 5 / 5 / 0 | 5 |
| strict_replay | 15 | Không áp dụng | Không áp dụng | 0 |
| Tổng | 60 | 30 | 15 / 15 / 0 | 15 |
[[/TABLE]]''',s,flags=re.S)
        s=s.replace('Đo bởi RQ2 (mỗi arm 5 correct heal, 5 refusal, 0 false heal; chi tiết §3.5.4)','Đo bởi RQ2 (mỗi nhánh có phục hồi: 5 đúng, 5 từ chối, 0 sai; chi tiết mục 3.5.4)')
        s=replace_paragraph(s,'Bundle `rq3-stability-commandcode-2`','Bundle RQ3 gồm 50 slot, 10 slot mỗi nhánh, 181 lượt gọi mô hình và không có blocked/error [36]. Oracle chấm cascade_agent và healing_replay đều 10/10, llm_agent 4/10, static_baseline và strict_replay đều 5/10. Tỉ lệ đạt sản phẩm lần lượt là 0,0; 0,5; 0,1; 1,0 và 0,5. cascade_agent dùng 85 lượt gọi, llm_agent dùng 96, ba nhánh còn lại không gọi mô hình. Cascade có 5 verdict passed nhưng gate refused và 5 verdict inconclusive; vì product_passed đòi verdict passed cùng gate passed hoặc không áp gate, tỉ lệ đạt sản phẩm bằng 0 dù oracle 10/10. static_baseline có 5 kết luận đạt sai trên 10 slot; cả 5 slot bị oracle chấm sai đều bị sản phẩm báo đạt. Bảng 3.11 tách các kết quả này khỏi hiệu chuẩn v8.')
        s=re.sub(r'(caption: Bảng 3\.11\..*?\n).*?\[\[/TABLE\]\]',r'\1'+'''source: metrics.json RQ3 và research-reproduction.md
| Nhánh | Oracle đúng | Sản phẩm đạt | Lượt gọi | Ghi chú |
|---|---|---|---|---|
| cascade_agent | 10/10 | 0/10 | 85 | Gate strict từ chối |
| healing_replay | 10/10 | 5/10 | 0 | Có phục hồi |
| llm_agent | 4/10 | 1/10 | 96 | Chính sách LLM |
| static_baseline | 5/10 | 10/10 | 0 | 5 false pass / 10 slot |
| strict_replay | 5/10 | 5/10 | 0 | Không phục hồi |
[[/TABLE]]

Hiệu chuẩn v8 là phép đánh giá riêng, gồm 540/540 trial chấm được; bound Clopper–Pearson một phía là 0,0055, thấp hơn ngưỡng 0,01 và không phát sinh lượt gọi mô hình do dùng heuristic. Kết quả đủ điều kiện verified healing profile trong nghiên cứu; tự phục hồi production vẫn provisional, chưa được suy ra là an toàn trên mọi phân bố đầu vào [35].''',s,flags=re.S)
        s=replace_paragraph(s,'Ba finding trên','Kết quả cho thấy phải tách hoàn thành nhiệm vụ theo oracle, kết luận kiểm thử và gate. RQ1 có chênh lệch tỉ lệ đạt sản phẩm nhỏ ở mẫu 25 slot mỗi nhánh; phép ghép cặp hiện chỉ giữ 5 khóa nên chưa đủ cơ sở kết luận tương đương hay không kém hơn. RQ2 ghi nhận 0 phục hồi sai trên 30 lần thử ở ba nhánh có phục hồi; kết quả hữu hạn này không chứng minh xác suất sai bằng 0. RQ3 cho thấy gate có thể làm giảm tỉ lệ đạt sản phẩm dù oracle thành công, còn baseline thiếu assertion có thể đạt sai. Các số liệu mô tả bundle đã lưu, không phải lượt thực nghiệm mới. Hạn chế khác gồm alias mô hình chưa được xác nhận, ảnh hưởng cache provider và khả năng tổng quát từ ba ứng dụng benchmark sang môi trường production.')
        s=replace_paragraph(s,'Chương này đã trình bày phân tích yêu cầu','Chương này đã trình bày yêu cầu, mô hình thực thể và bảy ca sử dụng, đồng thời mô tả các tiểu luồng thiết kế có DAO cho ba mô-đun chính. Mỗi lời gọi xử lý trong sơ đồ tương tác có phương thức tương ứng với tham số vào và kiểu trả về. Phần triển khai phân biệt hợp đồng thiết kế với mã nguồn thực tế. Thực nghiệm giữ riêng kết quả sản phẩm và oracle, chỉ rõ mẫu số và giới hạn của phép phân tích; đây là cơ sở cho Kết luận.')
    if f=='03_KET_LUAN.md':
        s='''# KẾT LUẬN

Đồ án đã xây dựng AgentQA, một nền tảng kiểm thử web bằng AI agent, gồm API, worker, browser supervisor, scheduler, evaluator, giao diện web và CLI. PostgreSQL lưu dữ liệu điều phối và các revision bất biến; kho vật chứng lưu ảnh và trace. Agent thực hiện vòng quan sát–quyết định–hành động trên trình duyệt, còn kiểm chứng assertion và gate được tách khỏi chính sách quyết định. Ba ứng dụng taskboard, shopflow và canvasdesk cung cấp môi trường benchmark có đột biến giao diện và oracle độc lập [35].

Mô hình phân tích và thiết kế trình bày bảy ca sử dụng. Các biểu đồ lớp nêu đủ kiểu đầu vào và đầu ra; các biểu đồ tương tác thể hiện phương thức xử lý trước khi trả kết quả. Các lớp GD và DAO là giả định thiết kế theo quy trình môn học, được phân biệt với tên lớp và phương thức đã kiểm chứng trong mã nguồn [34], [35].

RQ1 gồm 50 slot với 468 lượt gọi mô hình. Hybrid đạt 7/25 và vision-first đạt 6/25 theo kết luận sản phẩm, tương ứng 0,28 và 0,24, chênh lệch thô 0,04. Oracle thành công tương ứng 16/25 và 19/25. Thống kê ghép cặp lưu trong bundle chỉ dựa trên 5 khóa sau khi các lượt lặp cùng khóa bị ghi đè; vì vậy không được dùng chênh lệch 0,2 hoặc p = 0,6498 của phép này như bằng chứng tương đương giữa hai nhánh trên đủ 50 slot [36].

RQ2 gồm 60 slot ở bốn nhánh, 15 lượt gọi mô hình. Ba nhánh có phục hồi đều ghi nhận 5 phục hồi đúng, 5 từ chối và 0 phục hồi sai; nhánh strict_replay không thử phục hồi. Ca twins có 20/20 slot từ chối trên cả bốn nhánh, tức 5/5 mỗi nhánh. RQ3 gồm 50 slot và 181 lượt gọi: oracle chấm cascade và healing replay đều 10/10, nhưng tỉ lệ đạt sản phẩm tương ứng là 0 và 0,5. Baseline tĩnh báo đạt 10/10 trong khi có 5 false pass. Những khác biệt này cho thấy cần báo cáo riêng oracle, verdict và gate [36]. Hiệu chuẩn v8 đạt 540/540 trial chấm được với bound 0,0055 dưới ngưỡng 0,01; trạng thái tự phục hồi production vẫn provisional [35].

Đóng góp của đồ án gồm kiến trúc tách quyết định khỏi kiểm chứng; cơ chế phục hồi có kiểm tra và ghi vết; quy trình đánh giá theo manifest, bundle và oracle độc lập. Các bundle cho phép kiểm tra cả kết quả âm tính và sự khác nhau giữa kết luận sản phẩm với kết quả nghiệp vụ. Những dữ liệu này chưa đủ để khẳng định hybrid ưu việt về chi phí hoặc tự phục hồi an toàn trên mọi ứng dụng.

Hạn chế chính là cỡ mẫu nhỏ, lỗi khóa ghép cặp bỏ qua lượt lặp, alias mô hình chưa được xác nhận và ảnh hưởng cache provider. Kết quả không bao phủ phân quyền đa tổ chức hoặc chi phí ở quy mô nhiều worker. Hướng tiếp theo là sửa phép ghép cặp theo đơn vị đã định trước, phân tích lại đầy đủ lượt lặp, rồi xác định cỡ mẫu mới trước khi chạy; mở rộng family benchmark; hoàn thiện giám sát và điều kiện triển khai phục hồi production. Mọi kết luận chi phí phải giữ trạng thái thiếu dữ liệu khi provider không cung cấp thông tin cần thiết.
'''
    if f=='03_CHUONG_3.md':
        for stem,caption,after in [
          ('h3_uc02_verify_class','Hình 3.7a. Các lớp kiểm chứng, áp gate và lưu trace của UC-02','h3_uc02_class'),
          ('h3_uc05_eval_class','Hình 3.13a. Các lớp đánh giá phục hồi và oracle của UC-05','h3_uc05_class')]:
            match=re.search(r'\[\[FIG\]\]\s*path: diagrams/png/'+after+r'\.png.*?\[\[/FIG\]\]',s,re.S)
            if not match:raise ValueError(after)
            block='\n\n[[FIG]]\npath: diagrams/png/'+stem+'.png\ncaption: '+caption+'\nsource: Nhóm thực hiện\n[[/FIG]]'
            s=s[:match.end()]+block+s[match.end():]
        s=s.replace('Lớp (Hình 3.7):','Lớp (Hình 3.7 và 3.7a):').replace('Lớp (Hình 3.13):','Lớp (Hình 3.13 và 3.13a):')
    # Route every requested UML through the newly rendered set; keep real screenshots and external figures.
    stems={p.stem for p in (W/'diagrams/vp_spec_week9').glob('*.json')}
    for stem in stems:s=s.replace('diagrams/png/'+stem+'.png','diagrams/week9/'+stem+'.png')
    # Remove inherited arbitrary scale reductions; exporter measures final readability.
    s=re.sub(r'^scale:.*\n','',s,flags=re.M)
    (W/f).write_text(s,encoding='utf-8')

# References remain a text source in WORK, separate from Word formatting logic.
spec=importlib.util.spec_from_file_location('old_export',ARCH/'export_docx.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
refs=m.REFERENCES
for group,entries in refs:
    for i,e in enumerate(entries):
        if e.startswith('OpenRouter '):entries[i]='OpenCode (n.d.). OpenCode Zen. https://opencode.ai/docs/zen/'
        if e.startswith('Cypress '):entries[i]='Cypress (n.d.). Launching browsers; Multi-tab testing. https://docs.cypress.io/app/references/launching-browsers ; https://docs.cypress.io/app/guides/multi-tab-testing'
refs.append(('Tài liệu môn học và nguồn nội bộ',[
 'Nguyễn Mạnh Hùng, Đỗ Thị Bích Ngọc (2020). Bài giảng học phần Thực tập tốt nghiệp 2, chuyên ngành Công nghệ phần mềm. Tài liệu môn học, tr. 72–113 (theo số trang PDF).',
 'Nhóm thực hiện (2026). AgentQA: kho mã nguồn và tài liệu thiết kế nội bộ. Đối chiếu src/agentqa/platform/runs, contracts, agent/planning, platform/experiments/analysis.py và docs/runbooks/research-reproduction.md.',
 'Nhóm thực hiện (2026). Bundle thực nghiệm AgentQA: rq1-observation-commandcode-3-1792647085; rq2-healing-commandcode-3-1792645698; rq3-stability-commandcode-2-1792404305. Nguồn: metrics.json, slots.jsonl và slot-summary.json trong artifacts/research.'
]))
(W/'04_TAI_LIEU_THAM_KHAO.md').write_text('\n\n'.join('## '+g+'\n\n'+'\n'.join(entries) for g,entries in refs),encoding='utf-8')
print('Updated manuscript and reference source')
