package ua.ztu.mapz.library.domain;

import java.time.LocalDate;
/** Контракт лабораторної №2. */
public interface Renewable {
    boolean canRenew(LocalDate on);
    boolean renew(int days);
}
