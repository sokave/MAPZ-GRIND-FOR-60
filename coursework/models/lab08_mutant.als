// Lab 08. Finite abstraction of the Lab 07 LibraryNotice VDM-SL module.
// attempts: 0 / positive; retryAt: future / due. No bounded growing counter
// or absolute clock is used: a forever-failing retry cycle remains possible.
module lab08_model_mutant

abstract sig Phase {}
abstract sig PrepPhase extends Phase {}
one sig Queued, Ready extends PrepPhase {}
one sig Paused, WaitingResult, RetryWait, Sent extends Phase {}
abstract sig MessageState {}
one sig PENDING, RETRY, SENT extends MessageState {}

abstract sig AttemptClass {}
one sig Zero, Positive extends AttemptClass {}
abstract sig DueState {}
one sig NotDue, Due extends DueState {}
abstract sig Payload {}
one sig Valid, Invalid extends Payload {}
abstract sig Availability {}
one sig Down, Up extends Availability {}

sig Reservation { var noticeOf: lone Notification }
sig Notification {
  payload: one Payload,
  var phase: lone Phase,
  var attempts: lone AttemptClass,
  var retryAt: lone DueState,
  var resumeTo: lone PrepPhase
}
var sig Registered in Notification {}
one sig Environment { var gatewayUp: one Availability }

// The business status is derived exactly as StatusOf in Lab 07.
fun StatusOf[n: Notification]: lone MessageState {
  n not in Registered => none else
    (n.phase = Sent => SENT else (n.phase = RetryWait => RETRY else PENDING))
}

pred KeepEnvironment { Environment.gatewayUp' = Environment.gatewayUp }
pred KeepProtocol {
  Registered' = Registered
  noticeOf' = noticeOf
  phase' = phase
  attempts' = attempts
  retryAt' = retryAt
  resumeTo' = resumeTo
}

fact Initial {
  no Registered
  no noticeOf
  no phase
  no attempts
  no retryAt
  no resumeTo
  Environment.gatewayUp = Down
}

pred Register[r: Reservation, n: Notification] {
  no r.noticeOf
  n not in Registered
  Registered' = Registered + n
  noticeOf' = noticeOf + r -> n
  phase' = phase + n -> Queued
  attempts' = attempts + n -> Zero
  retryAt' = retryAt
  resumeTo' = resumeTo
  KeepEnvironment
}

pred Prepare[n: Notification] {
  n in Registered
  n.phase = Queued
  n.payload = Valid
  phase' = phase ++ n -> Ready
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  resumeTo' = resumeTo
  KeepEnvironment
}

pred Pause[n: Notification] {
  n in Registered
  // MUTATED: the preparation-only Pause guard was removed.
  phase' = phase ++ n -> Paused
  resumeTo' = resumeTo ++ n -> (n.phase = Ready => Ready else Queued)
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  KeepEnvironment
}

pred Resume[n: Notification] {
  n in Registered
  n.phase = Paused
  some n.resumeTo
  phase' = phase ++ n -> n.resumeTo
  resumeTo' = resumeTo - n -> PrepPhase
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  KeepEnvironment
}

pred Send[n: Notification] {
  n in Registered
  n.phase = Ready or (n.phase = RetryWait and n.retryAt = Due)
  phase' = phase ++ n -> WaitingResult
  attempts' = attempts ++ n -> Positive
  retryAt' = retryAt - n -> DueState
  Registered' = Registered
  noticeOf' = noticeOf
  resumeTo' = resumeTo
  KeepEnvironment
}

// Up abstracts a healthy gateway that accepts the current valid request.
// Result processing is still subject to the worker fairness assumptions.
pred RecordSuccess[n: Notification] {
  n in Registered
  n.phase = WaitingResult
  Environment.gatewayUp = Up
  phase' = phase ++ n -> Sent
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  resumeTo' = resumeTo
  KeepEnvironment
}

// Down includes rejection, transport failure and a timeout from Lab 05.
pred RecordFailure[n: Notification] {
  n in Registered
  n.phase = WaitingResult
  Environment.gatewayUp = Down
  phase' = phase ++ n -> RetryWait
  retryAt' = retryAt ++ n -> NotDue
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  resumeTo' = resumeTo
  KeepEnvironment
}

// The callback's equality/inequality to the current attempt is abstracted
// as an input event; numeric attempt identifiers are not checked here.
pred RecordStale[n: Notification] {
  n in Registered
  n.phase = WaitingResult
  KeepProtocol
  KeepEnvironment
}

pred Reschedule[n: Notification] {
  n in Registered
  n.phase = RetryWait
  retryAt' = retryAt ++ n -> NotDue
  Registered' = Registered
  noticeOf' = noticeOf
  phase' = phase
  attempts' = attempts
  resumeTo' = resumeTo
  KeepEnvironment
}

// Relative time abstraction: now < retryAt becomes now >= retryAt.
pred Elapse[n: Notification] {
  n in Registered
  n.phase = RetryWait
  n.retryAt = NotDue
  retryAt' = retryAt ++ n -> Due
  Registered' = Registered
  noticeOf' = noticeOf
  phase' = phase
  attempts' = attempts
  resumeTo' = resumeTo
  KeepEnvironment
}

pred GatewayChange {
  Environment.gatewayUp' = Availability - Environment.gatewayUp
  KeepProtocol
}

pred Stutter {
  KeepProtocol
  KeepEnvironment
}

fact Behavior {
  always (
    Stutter or GatewayChange or
    (some r: Reservation, n: Notification | Register[r, n]) or
    (some n: Notification |
      Prepare[n] or Pause[n] or Resume[n] or Send[n] or
      RecordSuccess[n] or RecordFailure[n] or RecordStale[n] or
      Reschedule[n] or Elapse[n])
  )
}

// These are assertions to be verified, never facts constraining the traces.
// They translate Lab 07's map domains, injection and zero/positive counts.
pred Invariant {
  Registered = Reservation.noticeOf
  all n: Registered | one noticeOf.n
  {n: Notification | some n.phase} = Registered
  {n: Notification | some n.attempts} = Registered
  {n: Notification | some n.retryAt} = {n: Registered | n.phase = RetryWait}
  {n: Notification | some n.resumeTo} = {n: Registered | n.phase = Paused}
  all n: Registered |
    n.phase in WaitingResult + RetryWait + Sent implies n.attempts = Positive
  all n: Registered |
    n.phase in PrepPhase + Paused implies n.attempts = Zero
}

pred EventuallySent {
  all n: Notification | always (
    n in Registered and n.payload = Valid implies eventually n.phase = Sent
  )
}

// Operational progress assumptions; none assumes Sent or successful delivery.
pred WorkerFairness {
  all n: Notification {
    always (n.phase = Queued and n.payload = Valid implies eventually n.phase = Ready)
    always (n.phase = Paused implies eventually n.phase in PrepPhase)
    always (n.phase = Ready implies eventually n.phase = WaitingResult)
    always (n.phase = RetryWait implies eventually n.phase = WaitingResult)
    always (n.phase = WaitingResult implies eventually n.phase != WaitingResult)
  }
}

// A separate assumption about the environment, independent of the target state.
pred ServiceRecovers { eventually always Environment.gatewayUp = Up }

pred FullScenario {
  some n: Notification | eventually (
    n.phase = Ready and eventually (
      n.phase = Paused and eventually (
        n.phase = Ready and eventually (
          n.phase = WaitingResult and eventually (
            n.phase = RetryWait and n.retryAt = NotDue and eventually (
              n.phase = RetryWait and n.retryAt = Due and eventually n.phase = Sent
            )
          )
        )
      )
    )
  )
}

assert Safety { always Invariant }
assert SentIsTerminal {
  always (all n: Notification | n.phase = Sent implies n.phase' = Sent)
}
assert RetryRespectsDeadline {
  always (all n: Notification |
    n.phase = RetryWait and n.phase' = WaitingResult implies n.retryAt = Due)
}
assert HistoryIsRestored {
  always (all n: Notification |
    n.phase = Paused and n.phase' in PrepPhase implies n.phase' = n.resumeTo)
}
assert ReservationPersists {
  always (all r: Reservation | some r.noticeOf implies r.noticeOf' = r.noticeOf)
}
assert DeliveryWithoutAssumptions { EventuallySent }
assert DeliveryWithWorkers { WorkerFairness implies EventuallySent }
assert DeliveryAfterRecovery { (WorkerFairness and ServiceRecovers) implies EventuallySent }

// Only this assertion is executed in the mutation experiment.
check Safety for 2 but 4 Int, 8 steps expect 1
