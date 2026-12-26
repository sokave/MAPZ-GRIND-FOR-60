// Refinement of the diagnostic model after its structural counterexample.
module lab08_model_static_fixed
open lab08_model_static

fact ExclusiveActiveReservation {
  all c: Copy | lone r: Reservation | r.copy = c and r.state = ACTIVE
}

check NoDoubleActiveReservation for 5 but 5 Int expect 0
run FixedHistory { HistoryOfSameCopy } for 5 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 2 Reservation, exactly 2 Notification expect 1
