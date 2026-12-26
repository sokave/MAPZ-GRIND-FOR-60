package ua.ztu.mapz.library.domain;

import java.time.LocalDate;
import java.util.Objects;
public final class LibraryCard {
    private final String number;
    private final LocalDate validUntil;
    private CardStatus status=CardStatus.ACTIVE;
    private final Reader owner;
    LibraryCard(Reader owner,String number,LocalDate validUntil){
        this.owner=Objects.requireNonNull(owner);this.number=Objects.requireNonNull(number);
        this.validUntil=Objects.requireNonNull(validUntil);
    }
    public boolean isValid(LocalDate on){return status==CardStatus.ACTIVE && !on.isAfter(validUntil);}
    public void block(){status=CardStatus.BLOCKED;}
    public Reader owner(){return owner;} public String number(){return number;}
    public LocalDate validUntil(){return validUntil;} public CardStatus status(){return status;}
}
