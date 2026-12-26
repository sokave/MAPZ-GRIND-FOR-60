// Lab 08. University library: a diagnostic structural model of Lab 02.
// UTF-8. Identifiers follow the English aliases used in the earlier reports.
module lab08_model_static

abstract sig Person {}
sig Reader extends Person { card: lone LibraryCard }
sig Librarian extends Person {}

sig LibraryCard {}
sig Catalogue { editions: set Edition }
sig Edition {}

abstract sig CopyState {}
one sig AVAILABLE, RESERVED, LOANED, WITHDRAWN extends CopyState {}
sig Copy {
  edition: one Edition,
  state: one CopyState
}

abstract sig ReservationState {}
one sig ACTIVE, CANCELLED, EXPIRED, FULFILLED extends ReservationState {}
sig Reservation {
  reader: one Reader,
  copy: one Copy,
  state: one ReservationState,
  notice: one Notification
}

abstract sig MessageState {}
one sig PENDING, RETRY, SENT extends MessageState {}
sig Notification { state: one MessageState }

// Reverse end of Reader "1" *-- "0..1" LibraryCard from Lab 02.
fact ReaderCardMultiplicity {
  all c: LibraryCard | one card.c
}

// An edition can be absent from the active catalogue; it is in at most one.
fact CatalogueMultiplicity {
  all e: Edition | lone editions.e
}

// Reverse end of Reservation "1" -- "1" Notification.
fact ReservationNotificationMultiplicity {
  all n: Notification | one notice.n
}

// These are selected snapshot rules, not the complete business specification.
fact ActiveReservationUsesReservedCopy {
  all r: Reservation | r.state = ACTIVE implies r.copy.state = RESERVED
}

fact ReaderReservationLimit {
  all p: Reader | #{r: Reservation | r.reader = p and r.state = ACTIVE} <= 3
}

pred ReservationWithNotification {
  some r: Reservation |
    r.state = ACTIVE and some r.reader.card
}

pred HistoryOfSameCopy {
  some disj r1, r2: Reservation |
    r1.copy = r2.copy and r1.reader = r2.reader and
    r1.state = ACTIVE and r2.state = EXPIRED
}

assert CardsAreNotShared {
  all disj a, b: Reader | no a.card & b.card
}

assert NotificationsAreNotShared {
  all disj a, b: Reservation | a.notice != b.notice
}

// Deliberately a hypothesis, not a fact: association multiplicities alone
// do not encode the rule from the Lab 02 text about active reservations.
assert NoDoubleActiveReservation {
  all c: Copy | lone r: Reservation |
    r.copy = c and r.state = ACTIVE
}

// Five Int bits cover all cardinalities in scope 5 without wraparound.
run ReservationWithNotification for 4 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 1 Reservation, exactly 1 Notification expect 1
run HistoryOfSameCopy for 5 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 2 Reservation, exactly 2 Notification expect 1
check CardsAreNotShared for 5 but 5 Int expect 0
check NotificationsAreNotShared for 5 but 5 Int expect 0
check NoDoubleActiveReservation for 5 but 5 Int expect 1

// Validation question, not a consequence of UML inheritance in general:
// extends intentionally chooses disjoint person subclasses in this fragment.
run StaffAlsoReader { some Reader & Librarian } for 3 but 5 Int expect 0
