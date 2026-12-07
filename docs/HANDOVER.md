# Handover | Bàn giao

**For:** the person or team who takes over NNC Pipeline. It says what the system does today, how to run it, what
its results mean and do not mean, and what is still open. Details are in the documents it links.

**Cho:** người hoặc nhóm nhận NNC Pipeline. Tài liệu nói hệ thống làm được gì hôm nay, chạy thế nào, kết quả có
nghĩa gì và không có nghĩa gì, và việc gì còn mở. Chi tiết nằm ở các tài liệu được dẫn.

State on 2026-12-07, after phase 35 ([ROADMAP.md](ROADMAP.md)). Trạng thái ngày 2026-12-07, sau giai đoạn 35.

## 1. What it is | Hệ thống là gì

A Python orchestrator that takes a hardware specification and RTL, and runs AI agents (through Claude Code) and
open-source tools (Verilator, cocotb, Yosys, SymbiYosys) to produce verification evidence per requirement:
rules with citations → contract → assertions and tests written without seeing the RTL → simulation, coverage,
mutation, formal, CDC → report and traceability matrix. Four gates need a person. See [README.md](../README.md)
for the flow and [ARCHITECTURE.md](ARCHITECTURE.md) for the design.

Một orchestrator Python nhận spec và RTL, gọi agent AI (qua Claude Code) và công cụ mã nguồn mở để tạo bằng chứng
kiểm chứng theo từng luật: luật có trích dẫn → contract → assertion và test viết mà không xem RTL → mô phỏng,
coverage, mutation, formal, CDC → báo cáo và ma trận truy vết. Bốn gate cần người duyệt.

**Maturity | Mức độ:** a working prototype for research and demonstration. It is **not** a sign-off tool: no
result in this repository has been approved at G4 by a qualified person. Gates G1–G3 of the committed designs were
approved by an AI assistant on the owner's delegation, and every such approval says so.

Bản thử chạy được, dùng cho nghiên cứu và trình diễn. **Không** phải công cụ ký duyệt chip: chưa kết quả nào được
người có chuyên môn ký G4. G1–G3 của các thiết kế đã commit do trợ lý AI duyệt theo uỷ quyền, và mỗi lần duyệt đều
ghi rõ điều đó.

## 2. What is delivered | Bàn giao gồm những gì

| Item | Where | State |
|---|---|---|
| Orchestrator: stages, gates, CLI (`python -m nnc --help`) | `nnc/` | unit tests pass (`python -m unittest discover -s tests`) |
| Designs with every artifact | `designs/<ip>/` | table in [README.md](../README.md#all-designs--mọi-thiết-kế) |
| Reproduction kit per design (no agent) | `designs/<ip>/sim/` (`make help`) | rerun by CI on every push |
| Docker image and Codespaces | `Dockerfile`, `.devcontainer/` | `docker run --rm ghcr.io/thvkhang/nnc_pipeline` |
| Dashboard | `nnc ui` | drop a design in `inbox/`, press Run, review gates in the browser |
| Measurements | [EVALUATION.md](EVALUATION.md) | one section per phase |
| Plan and history | [ROADMAP.md](ROADMAP.md), [CHANGELOG.md](../CHANGELOG.md) | |
| Request for a G4 reviewer | [G4_REVIEW_REQUEST.md](G4_REVIEW_REQUEST.md) | nobody found yet |

## 3. Run it | Chạy

| Goal | Command | Agent cost |
|---|---|---|
| See it work, nothing installed | `docker run --rm ghcr.io/thvkhang/nnc_pipeline` | none |
| Check the tools | `python -m nnc doctor` | none |
| Replay a finished design from the committed answers | `python -m nnc demo ot_gpio --replay` | none |
| A new design, check the inputs and the estimate | `inbox/<name>/{spec,rtl}` then `python -m nnc run <name> --prepare-only` | none |
| A new design, whole flow | `python -m nnc run <name> --max-cost 10` (add `--gated` to stop at each gate) | about 1–15 USD per design so far |
| Dashboard | `python -m nnc ui` → http://127.0.0.1:8765 | as the runs you start |

On Windows the simulators run in WSL (`nnc doctor` checks both sides). Installation:
[GUIDE.md §0](GUIDE.md#0-install-once--cài-đặt-một-lần). Always set `--max-cost`: a run stops before a call that
would pass it, and the next run goes on from there.

Trên Windows, trình mô phỏng chạy trong WSL. Luôn đặt `--max-cost`: flow dừng trước lần gọi agent vượt trần, lần
chạy sau đi tiếp từ chỗ đó.

## 4. How to read a result | Đọc kết quả thế nào

- `UNREVIEWED` on a result: it was run past a gate nobody approved (`nnc run` without `--gated`).
- A check is **PASS** only from a tool run: an assertion that fired and never failed, or a test that passed. An
  assertion that never fired is NOT_HIT, never PASS.
- A failing test fails the checks its message names. When a test stops on another check (an embedded monitor),
  its own checks are listed as "stopped early", not failed ([EVALUATION.md §23](EVALUATION.md)).
- When an assertion of the RTL itself stops the simulation (`$stop`), the report says so in a row "Simulation
  stopped early"; the tests after it did not run, and assertion counts are lower bounds.
- A failure is never fixed by the flow on its own: triage (A9) proposes, a person decides. Verdict A = RTL fault,
  B = verification fault, C = the specification does not decide.
- Coverage points removed by a formal proof of unreachability are listed in `work/unr.md`; nothing is excluded by
  hand.
- What the results do not cover (behaviour the specification leaves open, parameters not run, rules not
  verifiable by simulation) is listed in each report (phase 31, [ROADMAP.md](ROADMAP.md)).

## 5. Open items | Việc còn mở

### Needs a qualified person | Cần người có chuyên môn

| Item | Where |
|---|---|
| G4 sign-off of every design | [G4_REVIEW_REQUEST.md](G4_REVIEW_REQUEST.md) |
| c_pcpi_mul CHK-001: when a new instruction comes one clock after the previous result, the RTL still shows the old `pcpi_wait`; the checker reads that as a broken handshake. Does the PCPI description allow it? (triage C) | `designs/c_pcpi_mul/work/triage.md` |
| c_lzc with `Width = 1`: the documentation says an all-zero input gives "the maximum number of zeros - 1" (0 for one bit), the RTL gives 1 | [EVALUATION.md §20](EVALUATION.md) |
| ot_rv_timer CHK-008: may a TL-UL host send a non-contiguous byte mask? | [G4_REVIEW_REQUEST.md](G4_REVIEW_REQUEST.md) |
| async_gray_fifo and ahb2axi_bridge findings | [G4_REVIEW_REQUEST.md](G4_REVIEW_REQUEST.md) |

These questions were not sent to the authors of the third-party designs, by the owner's decision.

Các câu hỏi trên chưa gửi cho tác giả của các thiết kế bên thứ ba, theo quyết định của chủ dự án.

### Owner's decisions | Quyết định của chủ dự án

Decided on 2026-12-07. Quyết định ngày 2026-12-07.

- The repository stays with its owner; partners get access, not ownership. Repo vẫn thuộc chủ dự án; đối tác
  được cấp quyền truy cập, không nhận quyền sở hữu.
- CI keeps pushing the Docker image to GHCR (public) on every push to main. Giữ việc CI đẩy image công khai.
- The old `feature/*` branches on GitHub are kept. Giữ các nhánh `feature/*` cũ.
- Old git history keeps the absolute paths of the development machine; it is not rewritten. Lịch sử git cũ giữ
  nguyên, không viết lại.

### Known technical limits | Giới hạn kỹ thuật đã biết

See [ROADMAP.md](ROADMAP.md#kế-hoạch-sau-bàn-giao-giai-đoạn-3640) for the plan. In short:
- Expression coverage terms that read a loop variable or a struct field through a function are not proven
  unreachable; they stay in the coverage as not hit.
- Some formal checks reach the time limit (ot_rv_timer CHK-011, see [EVALUATION.md §22](EVALUATION.md)).
- One CI job (`formal (uart_lite, wide)`) was cut by the runner; it is now split in four shards.
- Agents' answers vary between runs; the committed cache makes a rerun reproducible, not a new run identical.

## 6. Maintenance | Bảo trì

| Task | How |
|---|---|
| Unit tests (no tokens, no simulator) | `PYTHONIOENCODING=utf-8 python -m unittest discover -s tests` |
| README design table | `python -m nnc summary --readme README.md` (a unit test checks it) |
| Cost model after new runs | `nnc.costmodel.write(Path("designs"))` (a unit test checks it) |
| Formal result still holds | `python -m nnc formal-check <ip> [--config C] [--shard I/N]` |
| Input reach on open-source RTL | `python -m nnc corpus` |
| Licensed standards | keep them in `specs/` (ignored by git and Docker); a design whose rules quote one stays out of git like `designs/axi_std/` |
