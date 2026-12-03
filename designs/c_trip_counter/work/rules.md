# Rules for review (Gate 1)

```
rules in 9: kept 9 (fixed 0), merged 0, rejected 0, unreviewed 0; open questions 6 (raised 9, answered from the documents 3, duplicates 0)
calls: 4 (0 from cache)  cost US$0.1128
```

Approve with `nnc gate approve <design> G1_rules --by <name>` after reading this sheet.

## Open questions (the designer decides: `nnc answer <design> <n> "<decision>" --by <name>`)

1. TC-T1-01: Is the bound a fixed parameter or a runtime input? If it is an input and it changes to a value below the current count, should the counter trip or reset? (TC-T1-01) — *bound_i là cổng vào lúc chạy, vì tài liệu ghi 'set bound_i to j_bound' (T2:s1, T3:s5). Tài liệu không nói chuyện gì xảy ra khi bound_i đổi xuống thấp hơn giá trị đang đếm: trip, reset hay báo lỗi. Người thiết kế cần quyết định.*
   - **Decision:** none yet
2. Is trip_o a combinational output (en_i && last_o in the same cycle) or a registered one (one cycle later)? Does the counter reset to 0 in the same clock edge that consumes the last-iteration step? (TC-T2-04, TC-T2-05) — *T2:s5 chỉ nói trip_o bật khi bước bộ đếm ở lần lặp cuối, 'sau đó' bộ đếm reset. Tài liệu không nói trip_o là tổ hợp (en_i && last_o) hay qua thanh ghi. Cũng không nói bộ đếm có reset ngay tại cạnh xung nhịp đó hay không.*
   - **Decision:** none yet
3. What happens if delta_i or bound_i changes while a count is in progress? And what is q_o and last_o after a hardware reset, before the first en_i? (TC-T2-01, TC-T2-02, TC-T2-03) — *Tài liệu không nói hai điều. Thứ nhất: chuyện gì xảy ra khi delta_i hoặc bound_i đổi giữa lúc đang đếm. Thứ hai: giá trị của q_o và last_o sau khi reset phần cứng, trước lần en_i đầu tiên.*
   - **Decision:** none yet
4. CounterExceedsBound là lệnh kiểm tra chỉ có trong mô phỏng (SVA hoặc assert) hay là cờ lỗi đưa ra cổng? Nó báo vào chu kỳ nào: khi bộ đếm thật sự vượt j_bound hay ngay khi nhận cấu hình không hợp lệ? Câu trả lời quyết định quy tắc có kiểm tra được ở mỗi chu kỳ từ tín hiệu giao tiếp hay không. (TC-T3-02) — *Tài liệu chỉ nói cấu hình sai 'sẽ làm bật CounterExceedsBound assertion' (T3:s4). Tài liệu không nói nó chỉ là lệnh kiểm tra trong mô phỏng hay là cờ lỗi đưa ra cổng. Cũng không nói nó báo ở chu kỳ nào.*
   - **Decision:** none yet
5. Bộ đếm luôn bắt đầu từ 0 (như ví dụ {0 2 4 6}) hay có giá trị bắt đầu cấu hình được? Điều kiện 'dừng đúng tại giới hạn' phụ thuộc vào giá trị bắt đầu. (TC-T3-01, TC-T3-03) — *Ví dụ {0 2 4 6} và công thức bound_i = (N-1)*incr cho thấy bộ đếm bắt đầu từ 0 (T3:s3, T3:s5). Nhưng tài liệu không nói rõ giá trị bắt đầu luôn là 0, hay có cấu hình được không.*
   - **Decision:** none yet
6. Hành vi mong đợi là gì khi j_incr = 0 hoặc khi bộ đếm bị tràn bit trước khi tới j_bound? Khi đó CounterExceedsBound có báo lỗi không? (TC-T3-02) — *Tài liệu không nói hành vi khi delta_i (j_incr) = 0. Cũng không nói hành vi khi bộ đếm bị tràn bit trước khi tới giới hạn, hay CounterExceedsBound có báo trong các trường hợp này không.*
   - **Decision:** none yet

## Questions answered by the documents

- TC-T1-01: The quote says the counter resets both 'when it reaches' the bound and 'after it reaches' the bound. Which one is meant? Does the count ever show the bound value for one cycle before going back to 0, or does it go from bound-1 straight to 0? Is the reset value 0? Is there a 'trip' output pulse, and in which cycle is it asserted? → Bộ đếm phải dừng đúng tại giá trị giới hạn ở lần lặp cuối (T3:s1). Vì vậy q_o có hiện giá trị bound, không nhảy từ bound-1 về 0. Ví dụ dãy {0 2 4 6} với bound 6 cũng cho thấy điều này (T3:s3, T3:s4). Có cờ trip_o: nó bật khi en_i bước bộ đếm trong lúc đang ở lần lặp cuối, rồi sau đó bộ đếm reset (T2:s5). Tài liệu chưa nói rõ hai điều: giá trị reset có phải là 0 không (chỉ suy ra từ ví dụ), và trip_o bật cùng chu kỳ hay trễ một chu kỳ. [T3:s1, T3:s3, T3:s4, T2:s5]
- Which condition defines the 'last iteration' that asserts last_o? Is it q_o + delta_i > bound_i, or q_o == bound_i? This matters when bound_i is not an exact multiple of delta_i, and when bound_i = 0. → Lần lặp cuối là khi bộ đếm đứng đúng tại giới hạn, tức q_o == bound_i (T3:s1). Nếu bound_i không chia hết cho bước đếm thì đó là cấu hình không hợp lệ và sẽ làm bật lệnh kiểm tra CounterExceedsBound (T3:s3, T3:s4). last_o bật khi tới lần lặp cuối (T2:s4). Tài liệu không nói riêng về trường hợp bound_i = 0. [T2:s4, T3:s1, T3:s3, T3:s4]
- Đoạn trích của TC-T3-03 dùng tên delta_i và bound_i, còn TC-T3-01 và TC-T3-02 dùng j_incr và j_bound. Đây có phải cùng một cổng (chỉ số i/j theo từng chiều) hay là các tín hiệu khác nhau? → j_incr và j_bound là các giá trị của vòng lặp trong ví dụ, không phải cổng riêng. Chúng được đưa vào hai cổng delta_i và bound_i: 'Set delta_i to j_incr and bound_i to j_bound'. Vậy cả hai cách gọi cùng chỉ một cặp cổng. [T2:s1, T3:s5]


## c_trip_counter_Design_Specification.md

| ID | Spec ref | Str. | Actor | Check | Statement | Review |
|---|---|---|---|---|---|---|
| TC-T1-01 |  | MUST | system | both | The cc_trip_counter must automatically reset its count when it reaches the specified bound (trips), without needing an external reset. *(when: when the counter value reaches the specified bound)* | keep |
| TC-T2-01 |  | MUST | slave | scenario | q_o must track the inner loop variable j, starting at 0 and incrementing by delta_i each step up to bound_i. *(when: delta_i is set to j_incr and bound_i is set to j_bound)* | keep |
| TC-T2-02 |  | MUST | slave | scenario | Each assertion of en_i must step the counter by one loop iteration, advancing q_o by delta_i. *(when: en_i is asserted)* | keep |
| TC-T2-03 |  | MUST | slave | both | last_o must be asserted when the counter reaches the last iteration of the loop bounded by bound_i. *(when: counter has reached the last iteration of the loop)* | keep |
| TC-T2-04 |  | MUST | slave | assertion | trip_o must be asserted when en_i steps the loop during the last iteration, i.e. while last_o is asserted. *(when: en_i is asserted during the last iteration)* | keep |
| TC-T2-05 |  | MUST | slave | both | After stepping during the last iteration, the counter must reset so that q_o returns to its initial value of 0. *(when: after the loop is stepped during the last iteration (trip_o asserted))* | keep |
| TC-T3-01 |  | MUST | source | scenario | The bound input j_bound must be chosen so the counter, stepping by j_incr, lands exactly on j_bound on the last iteration. | keep |
| TC-T3-02 |  | MUST | system | both | The CounterExceedsBound assertion must fire when the counter sequence, stepping by j_incr, does not land exactly on j_bound and exceeds it. *(when: when the counter would step past j_bound without landing exactly on it)* | keep |
| TC-T3-03 |  | SHOULD | source | scenario | To track a loop with increment incr and N iterations, delta_i should be set to incr and bound_i to (N-1)*incr. *(when: when tracking a loop induction variable with increment incr and N iterations)* | keep |
