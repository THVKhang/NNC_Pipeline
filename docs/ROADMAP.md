# Kế hoạch các giai đoạn tiếp theo (từ 2026-11-21)

Trang này liệt kê các bước của giai đoạn 17 đến 22. Mỗi bước có **điều kiện xong** kiểm được bằng lệnh. Một bước chỉ được đánh dấu xong khi điều kiện đó đúng.

Các ràng buộc sau vẫn giữ nguyên:
- **Không ai ký G4 thay người có chuyên môn.** Claude không ký G4.
- Không sửa RTL, test, assertion hay giá trị kỳ vọng được giao chỉ để cho qua. Không nới check.
- Không báo gì cho tác giả upstream.
- Các tài liệu chuẩn có bản quyền (`specs/*.pdf`, `designs/axi_std/`) không đưa vào git.
- Từ 2026-11-21, người dùng cho phép push thẳng lên `main` mỗi bước đã xong và đã kiểm ("mọi bước chạy qua cứ push lên main nếu hoàn thiện"). Không push việc còn hỏng.

## Giai đoạn 17: đóng gói để người khác cài và chạy được

**Trạng thái (2026-11-21):** 17.1–17.6 xong, xem [CHANGELOG.md](../CHANGELOG.md) mục 0.2.0. Cụ thể:
- wheel có đủ `nnc/data/*.md` và `nnc/simlib/nnc_cocotb.py`;
- cài trong venv sạch trên WSL: `nnc --version` in 0.2.0, `nnc doctor` PASS, và `nnc kit-check ot_rv_timer` chạy từ ngoài repo ra SAME OUTCOME;
- CI có job `install`;
- có lệnh `nnc review-kit` và `nnc summary`.

17.7 xong: CI xanh, `main` đã được đưa lên commit 4666c59 (2026-11-21), theo lời người dùng.

**Mục tiêu.** Một máy mới chạy `pip install` từ repo là có lệnh `nnc` chạy được, không cần mở mã nguồn.

| # | Bước | Điều kiện xong |
|---|---|---|
| 17.1 | Đưa file dữ liệu vào gói. Hiện `nnc/gen_rtl.py` đọc `docs/RTL_RULES.md` và `nnc/specdraft.py` đọc `docs/SPEC_TEMPLATE.md` bằng đường dẫn ra ngoài gói. `nnc/simlib/` lại không có `__init__.py`, nên `nnc_cocotb.py` không vào wheel. Cách sửa: chép hai file `.md` vào `nnc/data/` (bản trong `docs/` vẫn là bản gốc, và một unit test kiểm hai bản giống nhau), đọc qua `importlib.resources`, rồi khai báo `package-data` trong `pyproject.toml`. | `python -m build` tạo wheel. `unzip -l` cho thấy wheel có `nnc/data/*.md` và `nnc/simlib/nnc_cocotb.py`. |
| 17.2 | Kiểm tra cài sạch: tạo venv mới, cài wheel (không dùng `-e`), chạy `nnc doctor` và `nnc kit-check sync_fifo` từ một thư mục ngoài repo. | Cả hai lệnh trả mã 0. Ghi lại lệnh vào CI thành một job `install`. |
| 17.3 | Phiên bản `0.2.0` trong `pyproject.toml`, và `nnc --version`. | `nnc --version` in `0.2.0`. |
| 17.4 | `CHANGELOG.md`: liệt kê theo giai đoạn 1–17, mỗi giai đoạn trỏ tới mục tương ứng trong `docs/EVALUATION.md`. | File có mục `0.2.0`. |
| 17.5 | Bảng thiết kế trong `README.md`: cả 12 thiết kế, mỗi dòng ghi test, formal, mutation và trạng thái G4 (luôn là "chưa ký"). | Số trong bảng khớp `work/report.json` của từng thiết kế. Một unit test so hai nguồn này. |
| 17.6 | Lệnh `nnc review-kit <ip>`: gom vào một thư mục `review_kit/` (hoặc một file `.zip`) mọi thứ người duyệt G4 cần cho một thiết kế, không cần chạy công cụ: review packet, report, spec, rules, contract, formal và triage, mutation kèm kết quả tương đương, NOTICE, trace VCD của các phản ví dụ, và một `CHECKLIST.md` chứa các câu hỏi lấy từ `docs/G4_REVIEW_REQUEST.md`. Lệnh không chép tài liệu chuẩn có bản quyền. | Unit test: kit có đủ các file, không có file nào trong `spec/standards/` mà NOTICE không cho phép chép, và `CHECKLIST.md` có ô ký trống. |
| 17.7 | CI xanh trên nhánh, rồi **hỏi người dùng** trước khi mở PR vào `main`. | CI xanh. Người dùng trả lời. |

## Giai đoạn 18: đo kết quả trên thiết kế công nghiệp thứ hai, đo độ ổn định

**Mục tiêu.** Kiểm xem kết quả của OpenTitan rv_timer có lặp lại được không, và đo xem các agent cho kết quả ổn định đến đâu.

| # | Bước | Điều kiện xong |
|---|---|---|
| 18.1 | Chọn IP OpenTitan thứ hai có tham số, ví dụ `gpio` hoặc `pattgen`, để có nhiều cấu hình. Ghi NOTICE (Apache-2.0) như với rv_timer. | `nnc spec-lint` chạy xong. Các quyết định spec D-xxx được ghi lại. |
| 18.2 | Chạy flow đầy đủ đến G3, kể cả formal (slang) và mutate-equiv. | `work/report.md` có đủ mọi mục. |
| 18.3 | So với testbench UVM của OpenTitan, chỉ dùng số liệu công khai (coverage của họ). Không chép testbench vào repo. | Một bảng so sánh trong EVALUATION. |
| 18.4 | Độ ổn định: chạy lại `extract` và `plan` 3 lần trên cùng một thiết kế nhỏ, rồi đo mức trùng nhau của rules và checks. Đo trước chi phí của một lần chạy và hỏi người dùng nếu vượt ngân sách. | Một bảng độ trùng trong EVALUATION. |

**Trạng thái (2026-11-21):**
- 18.1 xong: `designs/ot_gpio`, gồm 19 gap của spec-lint, quyết định D-001..D-022, 268 rules và 38 checks. G1 và G2 đã duyệt theo uỷ quyền.
- 18.4 xong: [EVALUATION §10](EVALUATION.md), [designs/uart_lite/stability/](../designs/uart_lite/stability/README.md).
- 18.2 xong ([EVALUATION §11](EVALUATION.md)):
  - mô phỏng: 26/26 test và 13/13 assertion ở 5 lần chạy;
  - formal: 10 PROVEN, không còn phản ví dụ;
  - mutation: 58,3 %, bỏ các mutant tương đương thì còn 77,8 %;
  - 4 lỗi verification do A17 sửa, không có sửa tay.
- 18.3 xong: §11.2.
- 18.5 xong: §11.1.
- 17.7 xong.

Chi phí giai đoạn 18: khoảng US$23 (độ ổn định US$5.2, ot_gpio US$17.9). **Dừng và hỏi người dùng nếu tổng vượt khoảng US$50.**

### Việc làm tiếp khi `gen-env` của ot_gpio chạy xong (chi tiết của 18.2)

| # | Bước | Điều kiện xong |
|---|---|---|
| 18.2.1 | Kiểm `verif/formal/nnc_env.sv`: các giả định phải lấy từ D-014, D-016, D-017, D-022 (`i_a_valid` = 0 trong reset và chu kỳ đầu sau reset, `a_param` = 0, không viết lệnh có `i_a_instr` = 1). Không giả định nào được ràng buộc output của DUT. | Lint sạch. Mỗi `assume` trỏ tới một rule hay một quyết định D-xxx. |
| 18.2.2 | Duyệt G3 theo uỷ quyền (`--by "Claude (delegated by GabrielHCMUT)"`, ghi chú "Not a hardware designer's review"). Trước đó đọc lướt SVA và test, so với D-xxx: các cửa sổ "không kiểm" (D-004, D-005, D-007, D-017) phải được tôn trọng. Nếu checker kiểm cái mà quyết định nói là không kiểm thì không duyệt, mà sửa theo loại B. | `nnc status ot_gpio` cho thấy G3 đã duyệt. |
| 18.2.3 | Mô phỏng cả run set: `base` (seed 1, 2), `sync_off`, `straps_off`, `min`. | Có `work/results.json` gộp đủ 5 lần chạy. |
| 18.2.4 | `nnc triage`. Loại B (verification sai): chạy `nnc fix-verif`, nếu chưa được thì sửa tay và ghi vào NOTICE. Loại A (RTL OpenTitan sai): ghi lại, **không sửa RTL**. Loại C (spec không rõ): **dừng và hỏi người dùng**. Loại E: đưa vào bước 18.2.5. | Mọi lỗi đều có loại. Không còn lỗi loại B nào chưa sửa. |
| 18.2.5 | Chạy formal (slang, depth 32) cho từng cấu hình. Phản ví dụ loại E được đưa lại cho A13 (`gen-env`), tối đa 2 vòng. | Có `work/formal.md`. Mọi CEX đều đã được phân loại. |
| 18.2.6 | `nnc mutate`, rồi `nnc mutate-equiv` cho các mutant sống sót. Lệnh này lưu sau từng mutant, nên bị ngắt thì chạy lại để làm tiếp. | `work/mutation.json` có điểm mutation và mục `equivalence`. |
| 18.2.7 | `nnc report`, `nnc review-kit ot_gpio`, `nnc kit ot_gpio`, rồi `kit-check` trên WSL. | `work/report.md` đủ mọi mục. Kit cho kết quả SAME OUTCOME. |
| 18.2.8 | Cập nhật tài liệu: EVALUATION §11 (gpio), ARCHITECTURE §25, một mục ot_gpio trong G4_REVIEW_REQUEST (các câu hỏi cho người duyệt), bảng README (`nnc summary --readme README.md`), CHANGELOG, và ot_gpio trong ma trận CI (kit, kit-configs, formal). | Unit test bảng README qua. Mọi unit test qua. |
| 18.2.9 | Commit và push, chờ CI. **Không ký G4.** | CI xanh trên nhánh. |

### Sau 18.2

| # | Bước | Điều kiện xong |
|---|---|---|
| 18.3 | So với testbench UVM của OpenTitan cho gpio và rv_timer, chỉ dùng số liệu công khai (dashboard coverage, danh sách test trong testplan `.hjson`). Không chép testbench vào repo, chỉ ghi nguồn và commit tham chiếu. Nói rõ hai bên đo những thứ khác nhau: coverage của họ khác mutation score của mình. | Một bảng so sánh trong EVALUATION. |
| 18.5 | So rv_timer với gpio: tỉ lệ lỗi verification loại B, số quyết định D-xxx cần đến, chi phí agent, điểm mutation. Từ đó kết luận kết quả của rv_timer có lặp lại được không. | Một đoạn kết luận trong EVALUATION §11. |
| 17.7 | **Hỏi người dùng** có mở PR từ `feature/phase-12-17` vào `main` không. | Người dùng trả lời. |

## Giai đoạn 19: coverage đúng phạm vi và cao hơn

**Mục tiêu.** Coverage chỉ đếm phần có trong thiết kế, không loại bằng tay, và phần còn thiếu được bù bằng test mới. Xem [SIGNOFF_SCOPE.md](SIGNOFF_SCOPE.md).

| # | Bước | Điều kiện xong |
|---|---|---|
| 19.1 | Phạm vi coverage do công cụ tính: hàm package không được gọi (`verilator --json-only`), bit hằng số (Yosys). Điểm đã chạy thì vẫn tính. Tín hiệu mà hai công cụ mâu thuẫn thì tính nguyên. | Unit test. `scope_conflicts` = 0 trên mọi thiết kế. Báo cáo ghi số trên mọi điểm bên cạnh. |
| 19.2 | Con số phụ "không tính module đã verify riêng" (`coverage_preverified`), theo danh sách cover.cfg của OpenTitan. | Hai IP OpenTitan có thêm dòng trong báo cáo. |
| 19.3 | Closure bằng agent (A10/A11) cho các metric dưới 90 % (mốc V2 của OpenTitan), ưu tiên toggle và functional của gpio và rv_timer. Test mới thêm vào, không bỏ test cũ. G3 duyệt lại theo uỷ quyền. | Metric đạt 90 %, hoặc phần còn lại được giải thích (không đạt được bằng kích thích hợp lệ). |
| 19.4 | Một cấu hình run set với giá trị khởi tạo ngẫu nhiên (`--x-initial unique`, `+verilator+rand+reset+2`) để lộ flop thiếu reset. | Cấu hình chạy trên ít nhất một thiết kế. Kết quả được ghi lại. |
| 19.5 | (Sau) Chứng minh unreachable bằng formal cho các điểm mà lan truyền hằng số không chứng minh được, ví dụ bit cao của phép trừ. | Điểm chỉ bị loại khi có bằng chứng PROVEN. |

**Trạng thái (2026-11-21):** 19.1 và 19.2 xong.
- gpio: line 52,5 % → 96,5 %, block 44,5 % → 93,6 %, toggle 84,0 % → 87,5 %.
- rv_timer: line 24,2 % → 92,3 %, block 29,6 % → 87,8 %, toggle 80,3 % → 83,1 %.
- sync_fifo: toggle 70,6 % → 87,7 %.
- 19.3 làm một phần.
  - gpio: functional 90 → 95 % (2 test). Toggle không thêm được test: 18 lời khẳng định unreachable, người duyệt cần xem.
  - axi2apb: toggle 75,1 → 86,4 % (6 test).
  - rv_timer: chưa chạy closure, vì phần còn thiếu là nhánh có điều kiện hằng, chờ 19.5.
- 19.4: xong (2026-11-24). Sửa ba lỗi của bộ chạy ở thời điểm 0 (input, checker ở cạnh clock đầu, cạnh reset). Thử trên 15 thiết kế: 14 giống bản ghi, ahb2axi_bridge fail thêm CHK-012, nhiều khả năng là triệu chứng mới của lỗi RTL đã có trong bản ghi. uart_lite có cấu hình `xrand` trong run set. gen_sync_fifo không có lỗi riêng của x_init (test đó đã fail trong bản ghi).
- 19.5: xong (2026-11-24). `nnc sim --unr` chứng minh bằng SymbiYosys rằng một bit toggle chưa phủ không thể đổi sau reset đầu tiên (input tự do). Chỉ bit PROVEN trong mọi cấu hình mới bị loại.
  - Mỗi task có guard (pha kiểm phải tới được) và control (một flop mà mô phỏng đã toggle phải đổi được trong model). Nếu một trong hai không FAIL thì task không kết luận gì. Hai cơ chế này bắt được lỗi proof rỗng của bản đầu (một clock: bộ đếm cạnh không bao giờ đếm).
  - Toggle: sync_fifo 87,7 → 100 %, axi2apb 86,4 → 100 %, ahb2axi 75,9 → 84,1 %, gpio 87,5 → 89,6 %, rv_timer 83,1 → 83,9 %. c_uart: 48 counterexample, không loại bit nào. Test và check của 13 thiết kế không đổi.
  - Chưa làm (giai đoạn 23): trường struct, hai thiết kế bất đồng bộ (Yosys không đọc được model đồng bộ chỉ dùng trong mô phỏng), điểm line/block.

## Giai đoạn 20: kiểm tra cắt miền clock/reset (CDC/RDC)

**Mục tiêu.** Biến RR-33 (tín hiệu sang miền khác phải qua bộ đồng bộ) từ "người xem" thành "code kiểm".

| # | Bước | Điều kiện xong |
|---|---|---|
| 20.1 | `nnc cdc`: kiểm cấu trúc trên netlist Yosys cho từng cấu hình. Các loại kết quả: SYNC, SYNC_MULTIBIT, QUALIFIED, UNSYNC, FIRST_STAGE_READ, và reset từ miền khác. | Unit test với netlist dựng tay. |
| 20.2 | Chứng minh bước kiểm bắt được lỗi: làm hỏng bộ đồng bộ trong một bản sao của async_gray_fifo. | Hai lỗi cài vào đều bị báo là vi phạm. |
| 20.3 | Chạy trên 13 thiết kế. Báo cáo có dòng CDC và điều kiện sign-off. CI có job `cdc`. | 11 sạch, 2 cần review (async_gray_fifo, async_apb_bridge), 0 lỗi. Job CI xanh. |

**Trạng thái (2026-11-21):** 20.1–20.3 xong.

## Giai đoạn 21: đầu vào bất kỳ (spec và RTL không do flow viết)

**Câu hỏi.** "Hệ thống có chạy tốt với mọi spec và mọi code đầu vào không?"

**Mục tiêu.** Không công cụ nào hứa được "mọi". Flow được thiết kế để **không input nào cho ra kết quả sai mà không ai biết**:
- mỗi input nhận một trong bốn kết luận trước khi agent chạy;
- input nào cần chỉnh thì được chỉnh bằng code sinh tự động và có ghi lại;
- mức bao phủ được đo trên RTL mã nguồn mở mà flow chưa từng thấy.

Xem [INPUT_SUPPORT.md](INPUT_SUPPORT.md).

| # | Bước | Điều kiện xong |
|---|---|---|
| 21.1 | `nnc intake` (không agent): tìm file mà top cần qua các thư mục thư viện, chạy 4 công cụ (Verilator lint, cây elaborate, Yosys, yosys-slang), phân loại port, tìm clock và reset từ netlist, kiểm spec. Kết luận: ready / adapt / needs_input / unsupported. | Unit test. Cả 13 thiết kế đều ready. |
| 21.2 | `nnc adapt`: chép file thư viện vào rtl/, sinh wrapper chỉ nối dây cho port struct và mảng (dừng ở thời điểm 0 nếu layout đổi), sinh tài liệu interface (vai trò `interface`: contract đọc, agent trích luật không đọc). | gpio gốc của OpenTitan (7 port struct): wrapper lint sạch, mô phỏng chạy, contract đọc lại đúng bảng port. |
| 21.3 | Corpus: 6 kho mã nguồn mở, commit cố định, mỗi module là một top. Chạy intake, adapt, contract, kiểm port và mô phỏng khói (`--smoke`). | `corpus/results.md`. Mỗi lần dừng đều có lý do. Job CI `corpus`. |
| 21.4 | Sửa các lỗi flow mà corpus tìm ra: port trong `` `ifdef ``, port kiểu người dùng, thiết kế không có clock (clock ảo `nnc_clk`), reset bất đồng bộ trong netlist của slang, `import` trong header module, chỉ số bit âm (`[-1:0]`), tham số rộng hơn 32 bit hoặc kiểu enum, vector clock. | 13 thiết kế cũ cho kết quả y hệt (dut_ports, tb_top, interface). |
| 21.5 | Spec: đọc Word `.docx` và HTML (cả bảng), báo lỗi PDF scan, nhận từ khoá bắt buộc tiếng Việt. | Unit test. |
| 21.6 | (Tốn tiền agent, hỏi trước) Chạy mù end-to-end bằng agent trên vài thiết kế của corpus, không chỉnh tay. Ghi mọi lần phải can thiệp. | `work/blind_run.md` của từng thiết kế, EVALUATION §14. |

**Trạng thái:** 21.1–21.6 xong (2026-11-23). Corpus: 238 module, 232 chạy tới testbench. Trong đó 219 đạt mô phỏng khói. 13 bị assertion của chính thiết kế dừng lại, vì input ngẫu nhiên vi phạm luật input của nó. Còn lại: 2 dùng cấu trúc Verilator không hỗ trợ, 3 cần thêm đầu vào, 1 không hỗ trợ (VHDL), 0 lỗi flow. 21.6 (người dùng đồng ý): chạy mù 3 module, tổng 5,40 USD. c_pcpi_div: 9/9 check PASS, mutation 100 %. c_uart: 6/11 PASS; 4 lỗi loại C (README không nói rõ word nào bị bỏ khi overrun), người dùng chọn để mở cho người duyệt G4. c_axil_ram: tài liệu không mô tả hành vi, flow ra 0 luật và dừng. Lỗi flow tìm ra và đã sửa: reset đồng bộ (`opt_dff`), đọc AsciiDoc, tiêu đề setext, intake của thiết kế đã adapt.

## Giai đoạn 22: chạy thử trong một lệnh (Docker, demo không cần agent)

**Câu hỏi.** Người khác (nhà tuyển dụng, người review, một lab) muốn chạy thử dự án. Hiện họ phải tự cài Python,
cocotb, OSS CAD Suite đúng phiên bản, và WSL nếu dùng Windows. Việc này mất từ 30 phút đến vài giờ và dễ lệch
phiên bản.

**Mục tiêu.** Có một image Docker chứa đủ công cụ, đúng phiên bản CI đang dùng (`OSS_CAD_SUITE` 2026-11-07,
cocotb 2.1.0). Lệnh `nnc demo <ip>` chạy lại các bước không cần agent từ những gì đã commit, rồi so với kết quả đã
ghi. Giai đoạn này không tốn tiền agent.

**Không làm.** Không làm platform web cho người lạ tải RTL lên chạy. Lý do: phải trả tiền agent cho họ, phải chạy
code lạ trong sandbox, và người dùng thật của công cụ quen dòng lệnh và CI hơn.

| # | Bước | Điều kiện xong |
|---|---|---|
| 22.1 | `Dockerfile` ở gốc repo. Base `ubuntu:24.04`. OSS CAD Suite tải theo đúng tag của CI và kiểm SHA-256. Python 3.12 và `cocotb==2.1.0`. Cài `nnc` từ wheel của repo, không dùng `-e`. Chạy bằng user thường, không root. File `.dockerignore` loại `.git`, `corpus/.cache`, `designs/*/work/cache`, `specs/` và `designs/axi_std/`. | `docker build` thành công. `docker run <image> nnc doctor` in PASS. `verilator --version` trong image giống job `kit` của CI. |
| 22.2 | Trong container, `simhost` chạy công cụ tại chỗ, không qua WSL. Kiểm lại cách `default_host()` chọn host khi không có WSL. | Trong container, `nnc kit-check sync_fifo` ra SAME OUTCOME. |
| 22.3 | Lệnh `nnc demo <ip>` (không agent), chạy lần lượt: `intake --check`, `make regression` của kit, `kit-check`, `cdc --check`, và `formal-check` nếu có cờ `--formal` (vì formal chạy lâu). In bảng tóm tắt từng bước (SAME / DIFFERENT / thời gian) và đường dẫn tới `work/report.md`. Trả mã 0 chỉ khi mọi bước SAME. Không bao giờ gọi agent: nếu một bước cần agent thì báo và dừng. | Unit test cho danh sách bước và cho mã trả về. Trong container: `nnc demo sync_fifo` và `nnc demo ot_gpio` đều ra SAME, mỗi lệnh dưới 15 phút khi không có `--formal`. |
| 22.4 | **Điểm quyết định (hỏi người dùng).** Có commit cache câu trả lời agent (`designs/*/work/cache/`, khoảng 640 KB mỗi thiết kế, khoảng 8 MB cho 13 thiết kế) để phát lại cả các bước agent từ một bản clone sạch hay không? Trước khi commit phải quét cache: không chứa nội dung chuẩn có bản quyền (axi_std đã bị loại), không chứa token hay email. | Quyết định được ghi ở đây. Nếu đồng ý: `nnc flow sync_fifo` trên bản clone sạch chạy với 0 lần gọi agent và ra đúng các file đã commit. |
| 22.5 | Job CI `docker`: build image, chạy `nnc demo` trên 2 thiết kế bên trong image. Việc đẩy image lên GitHub Container Registry để ai cũng `docker pull` được là công khai ra ngoài, nên **hỏi người dùng trước**. | Job CI xanh. Nếu được phép đẩy: `docker pull ghcr.io/...` rồi `nnc demo sync_fifo` chạy được trên một máy khác. |
| 22.6 | `.devcontainer/devcontainer.json` dùng image này, để mở repo trong GitHub Codespaces hoặc VS Code Dev Containers là có sẵn công cụ. Người dùng tự dùng API key của họ nếu muốn chạy agent. | Container dựng được (kiểm trên CI bằng `devcontainers/ci`). Trong đó, `nnc demo sync_fifo` ra SAME. |
| 22.7 | README có mục "Chạy thử trong một lệnh / Run it in one command" (EN/VI). GUIDE có cách dùng Docker và Codespaces. CHANGELOG có mục 0.6.0. | README có các lệnh đúng như đã chạy ở 22.1–22.6. CI xanh. Push lên `main`. |

**Thứ tự và điểm dừng.**
- Làm 22.1, 22.2, 22.3, 22.5 (phần build và chạy trên CI), 22.6, rồi 22.7, sau đó push lên `main`.
- Hai việc phải dừng để hỏi người dùng: 22.4 (commit cache agent) và phần đẩy image công khai của 22.5.
- Nếu người dùng chưa trả lời, hai việc đó để mở. Phần còn lại vẫn xong và push được.

**Sau giai đoạn 22**, các việc chưa làm, theo thứ tự đề xuất:
1. Trang GitHub Pages: xong (`nnc site`, job CI `pages`, https://thvkhang.github.io/NNC_Pipeline/).
2. 19.4: xong.
3. 19.5: xong (xem giai đoạn 19).
4. 21.6: xong (xem giai đoạn 21).
5. Tiếp theo: giai đoạn 23.

**Trạng thái (2026-11-23):** 22.1–22.7 xong. Những gì đã kiểm:
- Image `Dockerfile` nặng khoảng 3 GB. Các công cụ FPGA flow không dùng đã bị bỏ.
- Trong container: `nnc doctor` PASS. `nnc demo sync_fifo ot_gpio --replay` cho kết quả SAME ở mọi bước, mất khoảng 2 phút.
- `nnc demo sync_fifo --formal` trong container: SAME (7 PROVEN, 2 BOUNDED, 1 TIMEOUT, 1 UNSUPPORTED, giống bản đã ghi), khoảng 11 phút.
- 22.4: người dùng đồng ý ("làm hết tất cả các bước"). Cache câu trả lời agent của 13 thiết kế đã được commit: 788 file, đã quét không có key, email hay đường dẫn máy. axi_std vẫn bị loại.
- Kết quả replay:
  - trích luật và review SAME trên 11 thiết kế có chạy hai bước này;
  - contract SAME trên 9 thiết kế;
  - async_apb_bridge, axi2apb_bridge, gen_apb_tlul_bridge, gen_sync_fifo bị NOT_CACHED ở contract, vì prompt đã đổi sau lần chạy gốc;
  - hai thiết kế `gen_*` không tự trích luật (luật dẫn xuất bằng `nnc derive`), nên bỏ qua.
- Các bước viết code không replay, vì file đã commit có thêm các sửa chữa của A17.
- 22.5: người dùng cho phép đẩy image lên GHCR. Job CI `docker` đẩy image mỗi lần push lên main.

## Giai đoạn 23: phần coverage còn lại sau 19.5, và x_init cho mọi thiết kế

**Mục tiêu.** Làm nốt những chỗ 19.4 và 19.5 chưa làm được. Mỗi bước có điều kiện xong đo được, và không bước nào loại điểm coverage bằng tay.

| # | Bước | Điều kiện xong |
|---|---|---|
| 23.1 | Tên trường struct. Verilator đặt tên riêng cho từng trường của struct (`tl_h2d.a_address`), còn Yosys chỉ có một net packed. Ghép hai cách đặt tên nhờ bố cục struct trong `verilator --json-only`. Dùng cho cả bit hằng (19.1) và UNR (19.5). | Unit test. Trên ot_gpio và ot_rv_timer, số tín hiệu "không có trong netlist" của `work/unr.md` giảm. Outcome không đổi. |
| 23.2 | UNR cho thiết kế có model chỉ dùng trong mô phỏng mà Yosys không đọc được (bộ đồng bộ ngẫu nhiên của async_gray_fifo và async_apb_bridge). Hướng làm: đọc bằng yosys-slang. Nếu dùng macro tổng hợp thì phải chứng minh phần bị thay không ảnh hưởng tới bit cần chứng minh. | Có kết quả UNR, hoặc ghi rõ vì sao không làm được. |
| 23.3 | UNR cho điểm line/block (nhánh chưa chạy). Chèn `assert` vào nhánh đó trong một bản sao của RTL (vị trí lấy từ cây JSON của Verilator), rồi chứng minh bằng SymbiYosys, vẫn có guard và control. Ví dụ: nhánh `if (EnableRacl)` của gpio, `reinit_i`. | Unit test. Điểm chỉ bị loại khi PROVEN. |
| 23.4 | x_init trong run set của mọi thiết kế: thêm cấu hình `xrand` và ghi vào bản ghi. | Mỗi thiết kế thêm 1–2 lần chạy. Kết quả của các cấu hình cũ không đổi. |
| 23.5 | Closure rv_timer (phần còn lại của 19.3) bằng agent A10/A11, làm sau 23.1. | Tốn tiền agent: hỏi người dùng trước. |
| 23.6 | Triage CHK-012 của ahb2axi_bridge dưới x_init, để xác nhận đây là triệu chứng của lỗi RTL đã ghi. | Tốn tiền agent: hỏi người dùng trước. |

**Thứ tự đề xuất.** 23.1 → 23.2 → 23.4 → 23.3. 23.5 và 23.6 chờ người dùng đồng ý chi phí. G4 vẫn chờ người có chuyên môn.

**Trạng thái (2026-11-24).** Kết quả ở EVALUATION §15.
- 23.1, 23.2, 23.4, 23.3: xong.
  - Block coverage: ahb2axi 77,1 → 97,1 %, rv_timer 87,8 → 99,3 %, gpio 93,6 → 99,5 %.
  - Không nhánh PROVEN nào từng chạy trong mô phỏng. Test và check không đổi.
- 23.5 và 23.6: người dùng đã đồng ý chi phí ("ok, xong thì làm tiếp 23.5 và 23.6").
- 23.5: xong, nhưng chưa đạt mục tiêu (US$3,44).
  - Expression của rv_timer (không tính `prim_*`) tăng 83,7 → 87,4 % nhờ 4 test mới; 27/27 test pass.
  - Mục tiêu 90 % chưa đạt: agent cho rằng 10 nhóm điểm không tới được từ port (input bị buộc hằng, lỗi integrity mà port không tạo được). Các điểm này vẫn được tính.
  - Việc có thể làm tiếp: chứng minh formal cho điểm expression, giống cách 23.3 làm cho nhánh.
  - G3 đã duyệt lại (ủy quyền).
- 23.6: xong (US$1,19).
  - Agent triage kết luận A_rtl_wrong, cùng gốc với lỗi RTL số 2 đã ghi: `w_cap_stop` không theo trạng thái, nên lệnh ghi đơn đọc AWADDR/AWSIZE từ bảng burst không có reset.
  - Không phải lỗi mới. Kết quả ở `work/triage_xrand_chk012.md`.
- Lưu ý: đường burst AXI của ahb2axi bị loại vì chết do lỗi RTL đã ghi, không phải do thiết kế. Người duyệt G4 cần xét.

## Giai đoạn 24: chứng minh điểm expression không tới được

**Mục tiêu.** 23.5 để lại các điểm expression mà agent cho là "không tới được từ port", nhưng chưa có công cụ nào chứng minh. Giai đoạn này chứng minh chúng bằng formal, giống cách 23.3 làm cho nhánh. Không tốn tiền agent. Không loại điểm nào bằng tay.

| # | Bước | Điều kiện xong |
|---|---|---|
| 24.1 | `nnc/unrexpr.py`: mỗi tổ hợp term chưa chạy (`(de==1) => 1`) thành một wire đánh dấu ở mức module, trong một bản sao của RTL (chèn trước `endmodule`, không thêm dòng). Wire bằng 1 đúng khi tổ hợp đúng. SymbiYosys chứng minh wire luôn bằng 0 sau reset đầu tiên, vẫn có guard và control. Chỉ thử khi term đọc ở mức module có cùng nghĩa: không biến vòng lặp, không tên cục bộ của generate/function, không gọi hàm, không tín hiệu bị chính khối đó gán blocking. | Unit test. Điểm chỉ bị loại khi PROVEN ở mọi cấu hình. |
| 24.2 | Chạy trên ot_rv_timer. Xem từng nhóm điểm mà 23.5 cho là không tới được: nhóm nào được chứng minh, nhóm nào không. | `work/unr.md` có phần expression. Test và assertion không đổi. Không điểm PROVEN nào từng chạy trong mô phỏng (`expressions_executed` = 0). |
| 24.3 | Chạy trên mọi thiết kế có `work/unr.json`. | Như 24.2, trên mỗi thiết kế. |
| 24.4 | EVALUATION, ARCHITECTURE, GUIDE, CHANGELOG. Push lên `main`. | CI xanh. |

**Trạng thái (2026-11-25).** 24.1–24.4 xong, kết quả ở EVALUATION §16. Không tốn tiền agent.
- rv_timer: 27 điểm PROVEN. Expression (không tính `prim_*`) 87,4 → 91,3 %, `nnc cover` báo `target_met` mà không thêm test. Phần lớn nhóm điểm agent cho là không tới được ở 23.5 nay đã được chứng minh. Nhóm `de` của `prim_subreg_arb.sv:33` có phản ví dụ (các instance gộp chung một điểm), RACL và các hàm `mubi4_*` chưa thử được: vẫn được tính.
- ahb2axi 71,9 → 82,9 %, sync_fifo 92,8 → 98,5 %, axil_regfile 95,7 → 100 %, gpio 64,9 → 85,0 %.
- Mọi thiết kế: `expressions_executed` = 0, test và assertion không đổi.
- Sửa trong lúc chạy: gpio có 616 marker trên một dòng, vượt giới hạn 40 000 token của Verilator. Marker giờ được chia đợt. Yosys không đọc phép chọn bit nối tiếp mà Verilator in cho trường struct (`reg2hw[321:312][3:2][0]`), nên marker gộp lại thành một phép chọn (`reg2hw[314]`).

| # | Việc còn mở | Điều kiện xong |
|---|---|---|
| 24.5 | Chứng minh theo từng cấu hình. Coverage tính mỗi điểm một lần cho mỗi cấu hình. Điểm chạm ở cấu hình này mà không chạm ở cấu hình kia hiện không được thử (async_apb_bridge: 223 điểm). Cần chứng minh điểm đó trong đúng cấu hình nó không chạm, rồi chỉ loại bản ghi của cấu hình đó. Áp dụng cho cả nhánh (23.3). | Unit test. `expressions_executed` = 0. |
| 24.6 | Thử thêm điểm mà 24 bỏ qua: term do khối tổ hợp gán blocking trước biểu thức (không gán lại sau nó), và tên mục enum khai báo ở mức module. | Unit test. `expressions_executed` = 0. |

**Trạng thái (2026-11-25).** 24.5 và 24.6 xong, kết quả ở EVALUATION §17. Không tốn tiền agent.
- async_apb_bridge expression 74,8 → 92,9 %, block 88,8 → 97,3 %. spi_master block và expression 100 %.
- rv_timer (cả thiết kế) 67,7 → 92,7 %, gpio 85,0 → 95,1 %. ahb2axi 82,9 → 86,4 % (FSM soft-reset của FIFO và trạng thái burst chết vì lỗi RTL số 2; người duyệt G4 cần xét).
- Mọi thiết kế: `expressions_executed` = `branches_executed` = 0, test và assertion không đổi.
- Còn chưa thử: term gọi hàm (`mubi4_*`), đọc biến vòng lặp hoặc hằng cục bộ của generate, chọn bit của mảng không phải `[H:0]` (RACL).

## Giai đoạn 25: bỏ file vào, chạy một lệnh, xem kết quả trên trình duyệt

Mục tiêu: người dùng không cần biết các lệnh của từng bước. Họ đưa spec và RTL vào, hệ thống tự chạy tới báo cáo
và hiển thị kết quả.

| Bước | Việc | Kiểm |
|---|---|---|
| 25.1 | Thư mục `inbox/<tên>/` (`spec/` một file, `standards/`, `rtl/`, `inbox.json` tùy chọn). Lệnh `nnc run <tên>`: tạo workspace, đăng ký tài liệu, intake, adapt nếu cần, rồi từng bước của flow. Ghi `work/run.json`. | Unit test. |
| 25.2 | Chạy tiếp từ chỗ dừng: gate đang chờ, bước lỗi; tài liệu đổi thì từ `ingest`, RTL đổi thì muộn nhất từ `sim`. Giữ câu trả lời và phê duyệt làm giữa hai lần chạy. | Unit test. Chạy thật (replay, không tốn tiền) trên bản sao spec và RTL của sync_fifo: lần 2 đi tiếp từ `contract`. |
| 25.3 | `nnc ui`: trang web trên máy (127.0.0.1), bảng mọi thiết kế, form tải lên, trang từng thiết kế (các bước, log, gate, báo cáo), nút Run và Stop. | Unit test (trang, tải lên, chặn request từ nơi khác, chặn đường dẫn ra ngoài). |
| 25.4 | README, GUIDE, `inbox/README.md`, CHANGELOG. Push lên `main`. | CI xanh. |

**Trạng thái (2026-11-25).** 25.1–25.4 xong. Chạy với agent thật trên một thiết kế mới tốn tiền nên chưa chạy:
người dùng tự bấm Run khi muốn. (Sửa ngày 2026-11-26: trước đây ghi "khoảng 2 USD một khối nhỏ" là sai. Chi phí
thật đã ghi: 2,4–2,8 USD cho hai module nhỏ nhất, 10–29 USD cho các thiết kế khác, xem EVALUATION §18.)

## Kế hoạch tiếp theo (từ 2026-11-25): giai đoạn 26–30

Sau giai đoạn 25, người dùng đã bỏ spec và RTL vào rồi bấm Run được. Các giai đoạn sau làm cho việc đó an toàn hơn
(không tốn tiền ngoài ý muốn), làm được trọn trên trình duyệt (kể cả duyệt gate), dễ đọc kết quả hơn, chạy được ở
máy khác, và cuối cùng đo bằng thiết kế mới với agent thật. Thứ tự đề xuất: 26 → 27 → 28 → 29 → 30. 26–29 không tốn
tiền agent. 30 tốn tiền, phải hỏi người dùng trước.

### Giai đoạn 26: bấm Run mà không sợ tốn tiền ngoài ý muốn

| Bước | Việc | Kiểm |
|---|---|---|
| 26.1 | Ước tính chi phí trước khi chạy, không gọi agent: số batch và token của extract (đã có `extract --dry-run`), cộng ước tính các bước sau theo số luật, lấy hệ số từ chi phí thật đã ghi của 13 thiết kế (`work/*.json`, mục usage). In ra ở `nnc run --prepare-only` và hiện trên trang trước nút Run. | Unit test. Trên các thiết kế đã chạy, ước tính nằm trong khoảng 0,5–2 lần chi phí thật đã ghi. |
| 26.2 | Trần chi phí: `nnc run --max-cost <USD>` (và ô nhập trên trang). Runtime của agent cộng dồn chi phí; trước mỗi lệnh gọi mới, nếu đã vượt trần thì dừng, ghi `stopped_budget` vào `work/run.json`. Lần chạy sau đi tiếp từ đó (cache giữ các câu trả lời đã trả tiền). | Unit test với backend giả có chi phí. |
| 26.3 | Lịch sử chạy: giữ mọi lần chạy (`work/runs/<thời điểm>.json` và log), không ghi đè. Trang thiết kế có danh sách lần chạy, chi phí và thời gian từng lần. | Unit test. |
| 26.4 | Hàng đợi: nhiều thiết kế bấm Run cùng lúc thì chạy lần lượt (hoặc tối đa N song song, theo số CPU), để máy không quá tải. | Unit test của hàng đợi. |

**Trạng thái (2026-11-26).** 26.1–26.4 xong.
- 26.1: công thức chi phí ≈ c·token^k khớp trên 13 thiết kế; ước tính chéo (bỏ từng thiết kế ra) nằm trong khoảng
  0,5–2 lần cho 10/13 thiết kế. Ba thiết kế lệch: async_gray_fifo (thật 77 USD, ước 23 USD, sửa nhiều lần),
  c_pcpi_div và ot_gpio (ước cao hơn thật). Xem EVALUATION §18.
- 26.2: `--max-cost`; chạy thử với trần 0 USD trên bản sao sync_fifo: dừng ở extract, không gọi agent nào.
- 26.3: lịch sử nằm ở `work/run_history/` (không phải `work/runs/` như kế hoạch, vì `work/runs/` đã dùng cho mô
  phỏng).
- 26.4: `nnc ui --parallel N`, mặc định 1.

### Giai đoạn 27: duyệt gate ngay trên trình duyệt

Hiện duyệt gate phải gõ lệnh. Mục tiêu: người duyệt làm hết trên trang, mà vẫn giữ quy tắc: phê duyệt luôn ghi tên
người thật, Claude không ký thay, G4 chỉ do người có chuyên môn ký.

| Bước | Việc | Kiểm |
|---|---|---|
| 27.1 | G1: trang luật có danh sách câu hỏi mở, mỗi câu một ô trả lời (như `nnc answer`). | Unit test: câu trả lời ghi vào `rules.json` giống hệt lệnh. |
| 27.2 | G2: trang contract có ô chọn và bỏ check kèm lý do (như `nnc plan --select/--exclude`). | Unit test như trên. |
| 27.3 | Nút Approve cho G1–G3: bắt buộc nhập tên và ghi chú; hiện các file đã đổi nếu gate STALE. Nút G4 chỉ hiện khi đủ điều kiện sign-off, có cảnh báo rằng đây là chữ ký của người có chuyên môn. Ghi rõ trên trang: phê duyệt qua web được ghi là của người nhập tên. | Unit test: gate APPROVED với đúng tên và ghi chú; không có tên thì từ chối. |
| 27.4 | Sau khi duyệt, bấm "Run tiếp" là chạy tiếp từ gate đó (đã có ở 25.2). | Chạy thử bằng replay trên bản sao sync_fifo, đi hết G1 → G3 trên trang. |

**Trạng thái (2026-12-03).** 27.1–27.4 xong. Chạy thử bằng replay trên bản sao sync_fifo: duyệt G1 trên trang, bấm
Run thì đi tiếp qua `contract` và dừng trước `gen-sva` chờ G2; duyệt G2 thì đi tiếp từ `gen-sva`. Tới đó replay
hết câu trả lời trong cache (assertion đã commit được viết bằng prompt cũ), nên chưa đi được tới `sim` bằng replay;
phần G3 → `sim` đã kiểm ở giai đoạn 25 bằng `--from sim`. Ký G4 không có ô xác nhận thì bị từ chối.

### Giai đoạn 28: kết quả dễ hiểu cho người không chuyên vi mạch

| Bước | Việc | Kiểm |
|---|---|---|
| 28.1 | Kiểm spec trước khi chạy (không agent): kết quả `nnc spec-check` hiện ngay sau khi tải lên (thiếu bảng port, thiếu mục, tên port không khớp RTL). | Unit test. |
| 28.2 | Trang lỗi: mỗi test hoặc check FAIL một dòng, kèm loại lỗi của triage (lỗi RTL / lỗi testbench / spec mơ hồ), luật bị vi phạm và câu spec gốc. | Unit test trên ahb2axi_bridge (20 lỗi đã biết). |
| 28.3 | Trang coverage: danh sách dòng và nhánh chưa chạy, mở được đoạn RTL quanh nó; đánh dấu điểm đã chứng minh không tới được (UNR). | Unit test. |
| 28.4 | Tóm tắt bằng lời cho mỗi thiết kế, sinh bằng code từ các con số (không agent): "25/25 test qua, 6 tính chất được chứng minh, còn 1 hết giờ...", tiếng Anh và tiếng Việt. | Unit test: câu khớp số trong `report.json`. |
| 28.5 | Xem dạng sóng của phản ví dụ formal (VCD) ngay trên trang, vẽ bằng SVG, không cần cài GTKWave. | Unit test với một VCD nhỏ. |

**Trạng thái (2026-12-03).** 28.1–28.5 xong, trong `nnc/readable.py` và các trang của `nnc ui`. Trang lỗi của
ahb2axi_bridge hiện đủ 20 test lỗi; bản đầu bỏ sót `test_regression_random` vì test đó không gắn với check nào,
đã sửa. File VCD không nằm trong git (`work/formal/*.vcd`), nên trang sóng chỉ có trên máy đã chạy formal.

### Giai đoạn 29: chạy ở máy khác

| Bước | Việc | Kiểm |
|---|---|---|
| 29.1 | Docker: `docker run -p 8765:8765 <image> nnc ui` mở được dashboard từ máy chủ. Cần tùy chọn `--host` và một mã truy cập (token in ra khi khởi động) khi không nghe ở 127.0.0.1. | Unit test: không có token thì 403. Job CI `docker` mở trang chính. |
| 29.2 | Codespaces: `.devcontainer` tự chuyển tiếp cổng 8765. | Kiểm trên CI bằng `devcontainers/ci`. |
| 29.3 | Đẩy image mới lên GHCR. Đây là việc công khai ra ngoài, nên **hỏi người dùng trước**. | `docker pull` rồi mở dashboard trên một máy khác. |

**Trạng thái (2026-12-03).** 29.1 và 29.2 xong: `nnc ui --host 0.0.0.0` cần mã truy cập (unit test; chạy thử lệnh
thật trên máy: không mã thì 403, mở link có mã thì vào được, POST không cookie thì 403); job CI `docker` mở dashboard
trong image, job `devcontainer` mở dashboard trong container phát triển. 29.3: job `docker` của CI vẫn tự đẩy image
lên GHCR mỗi lần push lên main (làm từ giai đoạn 22), nên image mới có dashboard sau lần push này; chưa kiểm
`docker pull` trên một máy khác (máy này không chạy Docker Desktop).

### Giai đoạn 30: đo bằng thiết kế mới, agent thật (tốn tiền, hỏi trước)

| Bước | Việc | Kiểm |
|---|---|---|
| 30.1 | Chọn 3–5 module trong corpus mà flow chưa chạy (có spec rõ, đủ nhỏ). Chạy qua inbox và dashboard, không sửa tay. Ghi mọi lần phải can thiệp. Ước tính theo 26.1: khoảng 3 USD cho module rất nhỏ, 10–30 USD cho module cỡ sync_fifo; tổng có thể 30–100 USD. Đặt trần `--max-cost` cho từng module. | `work/blind_run.md` từng module, EVALUATION mục mới. |
| 30.2 | Với mỗi module, cài 3–5 lỗi (`nnc inject`) và đo flow bắt được bao nhiêu. | Bảng tỉ lệ bắt lỗi. |
| 30.3 | Sửa các lỗi flow mà 30.1 và 30.2 tìm ra, rồi chạy lại bằng replay. | Unit test cho mỗi lỗi đã sửa. |

**Trạng thái (2026-12-03).** 30.1–30.3 xong, với 3 module (người dùng đồng ý chạy agent thật):
- c_lzc (common_cells `cc_lzc`), c_trip_counter (common_cells `cc_trip_counter`), c_pcpi_mul (picorv32
  `picorv32_pcpi_mul`). Chạy bằng `nnc run` qua inbox, không duyệt gate (UNREVIEWED), không sửa tay. Tổng chi phí
  agent 5,36 USD (1,79 + 1,29 + 2,28), dưới trần 5 + 5 + 12 USD.
- 30.2: cài 10 lỗi RTL, bắt được 9. Lỗi không bắt được (`clr_i` bị bỏ qua) nằm ở phần spec không nói tới.
- 30.3: 6 lỗi của flow đã sửa, mỗi lỗi có unit test: header trong thư mục con bị `adapt` chép phẳng; header không
  được gửi sang máy chạy công cụ; giá trị mặc định của tham số enum không có trong tài liệu interface (contract phải
  đoán, và đoán sai); `hierarchy -chparam` làm Yosys lỗi nội bộ (dùng `chparam -set`); bản ghi `adapt` và
  `gen_env.json` ghi đường dẫn tuyệt đối của máy (11 file `gen_env.json` cũ đã sửa); `nnc demo --replay` phát lại
  contract ở chế độ có gate dù bản ghi làm ở chế độ không duyệt. Replay cả 3 thiết kế: SAME. Chi tiết: EVALUATION §19.

## Kế hoạch tiếp theo (từ 2026-12-04): giai đoạn 31–35

Giai đoạn 30 cho thấy flow chạy được trên thiết kế mới, nhưng có ba chỗ yếu: chỗ spec không nói tới thì flow không
kiểm (`clr_i` của c_trip_counter, độ rộng của c_lzc) mà người dùng không được báo rõ; chỉ chạy một cấu hình tham số
nên mutant trong nhánh `generate` sống sót; coverage chức năng của c_pcpi_mul chỉ 16 %. Thứ tự đề xuất:
31 → 32 → 33 → 34 → 35. 31, 32 và 34 không tốn tiền agent. 33 và 35 tốn tiền, phải hỏi người dùng trước.

### Giai đoạn 31: báo trước chỗ spec không nói tới (không agent)

| Bước | Việc | Kiểm |
|---|---|---|
| 31.1 | `spec-check` liệt kê port và tham số của RTL mà spec không nhắc tới; hiện trên trang ngay sau khi tải lên. | Unit test: c_trip_counter báo `clr_i`; c_lzc báo `Width` không có dải giá trị. |
| 31.2 | Sau mô phỏng: liệt kê input giữ một giá trị suốt mọi test (đọc từ log hoặc coverage toggle), ghi vào `report.json` và tóm tắt ("`clr_i` luôn bằng 0, chưa được kiểm"). | Unit test trên c_trip_counter. |
| 31.3 | Trang kết quả có mục "Chưa kiểm" gom 31.1 và 31.2, để người dùng không tưởng nhầm là đã kiểm hết. | Unit test của trang. |

**Trạng thái (2026-12-04).** 31.1–31.3 xong, trong `nnc/readable.py`. Một port được coi là spec có nhắc khi tên
của nó, hoặc phần lõi bỏ tiền tố/hậu tố (`s_axil_awaddr` → `awaddr`), có trong spec; tham số so không phân biệt
hoa thường. Trên các thiết kế đã commit: c_trip_counter báo `clr_i` (spec không nhắc, mọi test giữ bằng 0) và
`Width`; c_lzc báo `Width` không có dải giá trị; ahb2axi_bridge báo `bid` và `rresp` giữ nguyên, `bresp` và `rid` chỉ đổi
một phần (phía AXI chưa bao giờ trả lỗi cho lệnh đọc); sync_fifo không báo gì. Khi một run set chạy nhiều cấu hình, coverage gộp đếm cùng
một bit nhiều lần, nên khi đó chỉ báo "một số bit", không báo con số. Các báo cáo đã commit được thêm mục này, phần
còn lại giữ nguyên.

### Giai đoạn 32: chạy nhiều cấu hình tham số (không agent)

| Bước | Việc | Kiểm |
|---|---|---|
| 32.1 | Tìm các giá trị tham số hợp lệ từ RTL (assertion, `$error`, kiểu) và spec; đề xuất 2–3 cấu hình (nhỏ nhất, mặc định, lớn). | Unit test trên c_lzc. |
| 32.2 | Chạy test và mutation ở mọi cấu hình (dùng cơ chế kit `min`/`wide` đã có); mutant chỉ bị giết khi ít nhất một cấu hình giết nó. | c_lzc: mutation tăng từ 33,3 %; ghi kết quả thật, không sửa test. |
| 32.3 | Test nào giả định một độ rộng cố định thì báo, không tự sửa. | Unit test. |

**Trạng thái (2026-12-04).** 32.1–32.3 xong, không gọi agent. `nnc params <ip> --sweep --write` đề xuất run set
(giá trị nhỏ nhất và một giá trị lớn hơn của từng tham số, lấy từ spec, hoặc từ chính assertion của RTL khi spec
không có); tham số không có dải giá trị ở đâu cả thì không chạy. c_lzc chạy `Width` = 1, 2, 5: mutation từ 33,3 %
lên 83,3 % (cùng 6 mutant); ở `Width = 1` cả hai test lỗi: input toàn 0 thì RTL cho `cnt_o` = 1, tài liệu ngụ ý 0.
Đây đúng là câu hỏi mà bước review đã nêu. Chưa có agent phân tích (triage cần agent), để người duyệt quyết.
Hai lỗi của flow lộ ra và đã sửa: test bench giữ độ rộng port của tài liệu interface (giờ đọc từ RTL đã elaborate
ở từng cấu hình); assertion do agent viết cho port 2 bit bị tính ở độ rộng khác (giờ không tính, và có báo).
Còn thiếu: assertion của c_lzc chỉ kiểm ở `Width = 2`; muốn assertion theo tham số thì contract phải mang biểu
thức độ rộng thay vì con số.

### Giai đoạn 33: lấp lỗ coverage chức năng (tốn tiền, hỏi trước)

| Bước | Việc | Kiểm |
|---|---|---|
| 33.1 | Bước mới: đưa agent viết test danh sách bin chức năng chưa trúng (không cho xem RTL, như A17), ghi thành test riêng. | Unit test bằng backend giả. |
| 33.2 | Chạy trên c_pcpi_mul (16,1 %). Ước tính 1–4 USD; đặt `--max-cost`. | Coverage chức năng trước/sau trong EVALUATION. |

**Trạng thái (2026-12-04).** Xong, tốn 2,71 USD (trần 4). Bước 33.1 đã có sẵn (`nnc cover --metric functional`);
sửa hai lỗi của flow: agent closure không được xem module cover nên không biết điểm cover lấy mẫu ở cạnh lên
(test helper của c_pcpi_mul hạ `pcpi_valid` sớm nửa chu kỳ, nên 22/26 điểm không bao giờ trúng); closure bị chặn
mãi bởi lỗi đã triage loại C. c_pcpi_mul: coverage chức năng 16,1 % -> 100 % sau một vòng. 7/9 test mới lỗi, triage
loại C, cùng câu hỏi mở CHK-001 (`pcpi_wait` hạ khi nào sau `pcpi_ready`), để người thiết kế quyết.

### Giai đoạn 34: dọn việc tồn (không tốn tiền)

| Bước | Việc | Kiểm |
|---|---|---|
| 34.1 | Job CI `formal (uart_lite, wide)` hay bị runner tắt giữa chừng: chia nhỏ hoặc giảm thời gian, để CI xanh mà không phải chạy lại tay. | 5 lần CI liên tiếp không phải chạy lại. |
| 34.2 | Coverage expression còn lại (term gọi hàm, biến vòng lặp, mảng RACL). | Unit test. |
| 34.3 | rv_timer CHK-011 (formal hết giờ): chia nhỏ tính chất. | Kết quả formal mới. |

**Trạng thái (2026-12-07).** Xong, không tốn tiền agent. 34.1: `nnc formal-check --shard I/N`; CI chạy `wide` của
uart_lite thành 4 phần (2 phần vẫn chưa đủ: phần 1/2 mất runner sau 50 phút trên CI); còn phải đếm 5 lần CI liên tiếp. 34.2: term
gọi hàm thuần của package và chọn bit hằng của mảng packed được chứng minh: ot_rv_timer expression 92,7 % → 95,4 %,
ot_gpio 95,1 % → 96,0 %. 34.3: chia CHK-011 làm hai nửa, cả hai vẫn hết giờ (bước 19–20/32); cái khó là độ sâu
của thiết kế, không phải độ lớn của tính chất; không đổi checker đã duyệt. Chi tiết: EVALUATION §22.

### Giai đoạn 35: một thiết kế cỡ vừa, agent thật (tốn tiền, hỏi trước)

| Bước | Việc | Kiểm |
|---|---|---|
| 35.1 | Chọn một module cỡ sync_fifo trở lên trong corpus mà flow chưa chạy, chạy như giai đoạn 30. Ước tính 10–30 USD; đặt trần. | `work/blind_run.md`, EVALUATION mục mới. |
| 35.2 | Cài lỗi, đo tỉ lệ bắt; sửa lỗi flow tìm ra. | Bảng tỉ lệ bắt lỗi, unit test cho mỗi lỗi sửa. |

**Trạng thái (2026-12-07).** Xong, tốn 3,15 USD (trần 30). Module: `cc_rr_arb_tree` của common_cells (cây phân xử
round-robin, 64 đầu vào mặc định). Không chọn module AXI vì luật sẽ trích chuẩn AMBA có bản quyền, không commit
được. Cấu hình mặc định: 10/10 check PASS, mutation 63,6 %; 7 cấu hình (sweep): 9/10 PASS, mutation 83,3 %. Cài 6
lỗi, bắt 6. Ba lỗi của flow đã sửa, mỗi lỗi có unit test: (1) assertion của chính RTL dừng mô phỏng bằng `$stop`
thì bộ đếm checker bị mất và checker đã fail bị ghi "chưa hit"; (2) sweep không thấy giá trị hợp lệ của tham số
`bit` và của `ASSERT_INIT(.., NumIn, ..)`; (3) báo cáo gán lỗi của một test cho mọi check trong tên test, kể cả khi
test dừng vì monitor của check khác (sửa xong: c_pcpi_mul 1/9 → 8/9 PASS; async_gray_fifo CHK-032 trước bị che,
nay FAIL đúng). Chi tiết: EVALUATION §23 và `designs/c_rr_arb_tree/work/blind_run.md`.

Bàn giao: [HANDOVER.md](HANDOVER.md) (2026-12-07).

## Kế hoạch sau bàn giao: giai đoạn 36–40

Mục tiêu: từ "bản thử chạy được" lên "công cụ người khác dùng được và tin được". Mỗi giai đoạn lớn có giai đoạn
nhỏ, mỗi giai đoạn nhỏ có các bước; cột Kiểm nói khi nào bước được coi là xong. **(tiền)** là bước tốn tiền agent,
phải hỏi chủ dự án trước và đặt `--max-cost`. Thứ tự đề xuất: 36 → 37 → 38 → 39 → 40; 36 cần người, nên bắt đầu
tìm người ngay, song song với các giai đoạn khác.

### Giai đoạn 36: kết quả được người có chuyên môn xác nhận (cần người)

Không có giai đoạn này thì không kết quả nào được gọi là "đã kiểm chứng".

| Nhỏ | Bước | Việc | Kiểm |
|---|---|---|---|
| 36.1 Tìm người duyệt | 1 | Gửi [G4_REVIEW_REQUEST.md](G4_REVIEW_REQUEST.md) cho giảng viên hoặc kỹ sư verification (chủ dự án gửi, không gửi cho tác giả các thiết kế bên thứ ba). | Có một người nhận lời. |
| | 2 | `nnc review-kit <ip>` cho 2 thiết kế dễ nhất (apb_tlul_bridge, sync_fifo). | Gói hồ sơ mở được trên máy người duyệt. |
| | 3 | Buổi hướng dẫn 30 phút: đọc review_packet, chạy `make` trong `sim/`. | Người duyệt tự chạy lại được. |
| 36.2 Duyệt từng thiết kế | 1 | Người duyệt đọc gói, ghi ý kiến; mỗi ý kiến thành một issue. | Danh sách issue. |
| | 2 | Câu hỏi mở (c_pcpi_mul CHK-001, c_lzc Width=1, rv_timer CHK-008, async_gray_fifo, các câu hỏi của c_rr_arb_tree) được trả lời bằng `nnc answer`. | Không còn "Decision: none yet" ở thiết kế đã duyệt. |
| | 3 | Sửa theo quyết định (contract, test, hoặc ghi RTL lỗi), chạy lại bằng replay hoặc agent **(tiền)**. | Báo cáo mới, gate cũ STALE được duyệt lại. |
| | 4 | Người duyệt ký hoặc từ chối G4 bằng tên của họ. | `nnc gate approve <ip> G4_signoff --by "<tên>"`. |
| 36.3 Đo độ đúng của luật | 1 | Người duyệt chấm 50 luật ngẫu nhiên của 2 thiết kế: đúng / sai / thiếu trích dẫn. | Tỉ lệ đúng ghi vào EVALUATION. |
| | 2 | Mỗi lỗi lặp lại của agent (ví dụ hiểu sai "may") thành một luật trong prompt + unit test. | Chấm lại 50 luật khác: tỉ lệ đúng không giảm. |

### Giai đoạn 37: báo cáo không bao giờ nói sai (không agent)

| Nhỏ | Bước | Việc | Kiểm |
|---|---|---|---|
| 37.1 Gán lỗi theo lần kiểm | 1 | Test ghi mỗi lần `assert` thành một dòng `NNC_TEST_CHECK CHK-nnn pass/fail` (thư viện `nnc_cocotb`), không suy từ lời báo lỗi. | Unit test. |
| | 2 | `check_status` dùng các dòng đó trước, lời báo lỗi chỉ là dự phòng (giai đoạn 35). | Báo cáo của mọi thiết kế không đổi hoặc đổi có giải thích. |
| | 3 | Test viết sai ID trong lời báo lỗi bị phát hiện (ID không có trong docstring và không phải monitor). | Unit test với test giả. |
| 37.2 Test chỉ hợp với cấu hình mặc định | 1 | Khi agent viết test, đưa thêm danh sách cấu hình của run set (nếu có). | Unit test prompt. |
| | 2 | Test dùng `not_verifiable` cho phần không áp dụng ở cấu hình đó, không assert sai. | c_rr_arb_tree: `NumIn_1` không còn lỗi kiểu "không có tranh chấp". |
| 37.3 Checker theo tham số | 1 | Contract mang biểu thức độ rộng (`Width`, `$clog2(Width)`) thay vì con số (đã ghi ở giai đoạn 32). | c_lzc chạy Width = 1, 2, 5 với cùng checker. |
| | 2 | `nnc adapt` ghi biểu thức từ khai báo cổng của RTL khi đọc được. | Unit test trên 5 module của corpus. |

### Giai đoạn 38: chạy được trên nhiều thiết kế hơn (một phần tốn tiền)

| Nhỏ | Bước | Việc | Kiểm |
|---|---|---|---|
| 38.1 Thiết kế lớn hơn | 1 | Chọn một module 1000–3000 dòng có tài liệu mở (ví dụ `cc_id_queue`, `cc_cdc_fifo_gray`, UART đầy đủ của verilog-uart). | Có `--prepare-only` và ước tính chi phí. |
| | 2 | Chạy cả flow **(tiền, ước tính 10–30 USD)**, ghi mọi can thiệp như giai đoạn 30/35. | `work/blind_run.md`. |
| | 3 | Cài 6 lỗi, đo tỉ lệ bắt; sửa lỗi flow tìm ra. | Bảng bắt lỗi, unit test cho mỗi lỗi sửa. |
| 38.2 Chuẩn có bản quyền | 1 | Cách chạy một thiết kế cần chuẩn có bản quyền (AXI) mà không commit phần trích dẫn: kết quả giữ ngoài git như `designs/axi_std/`, chỉ commit số đo. | Hướng dẫn trong GUIDE + unit test cho `.gitignore`. |
| 38.3 Đầu vào còn thiếu | 1 | Cổng interface ở top (`INPUT_SUPPORT.md`): sinh wrapper phẳng hoá cổng. | 3 module của corpus đang bị từ chối chạy được. |
| | 2 | Term expression đọc biến vòng lặp (`slice_idx`, 19 điểm của rv_timer): marker trong vòng `for` sinh ra. | Unit test; rv_timer expression tăng. |

### Giai đoạn 39: vận hành ổn định (không agent)

| Nhỏ | Bước | Việc | Kiểm |
|---|---|---|---|
| 39.1 CI | 1 | Đếm 5 lần CI liên tiếp không phải chạy lại tay (kiểm của 34.1). | Ghi số lần vào EVALUATION. |
| | 2 | Job nào quá 45 phút thì chia theo `--shard`, như uart_lite. | Không job nào quá 45 phút. |
| | 3 | Lỗi mạng (curl reset, blob not found) tự chạy lại một lần. | Không còn chạy lại tay vì mạng. |
| 39.2 Formal hết giờ | 1 | rv_timer CHK-011: thử bộ giải khác (abc pdr) và độ sâu nhỏ hơn có bằng chứng k-induction. | Kết quả mới, hoặc ghi rõ "không chứng minh được". |
| | 2 | Báo cáo tách "hết giờ" thành "đã kiểm tới bước N" để người duyệt biết độ sâu thật. | Unit test. |
| 39.3 Cài đặt | 1 | Thử cài từ đầu trên một máy Windows và một máy Linux khác theo HANDOVER.md, ghi mọi chỗ vướng. | Mỗi chỗ vướng thành một sửa đổi hoặc một dòng trong GUIDE. |
| | 2 | `nnc doctor` báo PATH có biến chưa bung (`%USERPROFILE%`) làm mất python. | Unit test. |

### Giai đoạn 40: người khác tự dùng được (không agent, trừ bước thử)

| Nhỏ | Bước | Việc | Kiểm |
|---|---|---|---|
| 40.1 Người dùng thử | 1 | Một sinh viên chưa biết dự án tự chạy một thiết kế của họ chỉ theo HANDOVER.md và dashboard **(tiền, trần 10 USD)**. | Ghi lại mọi câu hỏi họ phải hỏi. |
| | 2 | Mỗi câu hỏi thành một dòng tài liệu hoặc một thông báo rõ hơn trong `nnc ui`. | Người thứ hai chạy lại với ít câu hỏi hơn. |
| 40.2 Quyết định của chủ dự án | 1 | GHCR công khai: giữ hay tắt. | Workflow CI đổi theo quyết định. |
| | 2 | Lịch sử git có đường dẫn cũ: để nguyên hay viết lại (force-push, phải báo mọi người clone lại). | Quyết định ghi vào ROADMAP. |
| 40.3 Phát hành | 1 | Đánh số phiên bản 1.0 khi 36.2 có ít nhất một thiết kế được ký G4. | CHANGELOG có mục 1.0. |

## Việc còn mở, chờ người có chuyên môn (G4)

Xem [G4_REVIEW_REQUEST.md](G4_REVIEW_REQUEST.md). Riêng ot_rv_timer còn hai việc:
- CHK-008: TL-UL host có được gửi mask không liền khối (non-contiguous) không;
- CHK-011: formal hết giờ.
