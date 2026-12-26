package ua.ztu.mapz.library.domain;

public final class TransitionRejectedException extends IllegalStateException {
    private static final long serialVersionUID=1L;
    public TransitionRejectedException(String message) { super(message); }
}
