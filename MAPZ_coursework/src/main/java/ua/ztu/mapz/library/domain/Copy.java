package ua.ztu.mapz.library.domain;

import java.util.Objects;
public final class Copy {
    private final String inventoryNo;
    private CopyState state=CopyState.AVAILABLE;
    private final String location;
    private final boolean circulating;
    private final Edition edition;
    public Copy(String inventoryNo,String location,boolean circulating,Edition edition){
        this.inventoryNo=Objects.requireNonNull(inventoryNo);this.location=Objects.requireNonNull(location);
        this.circulating=circulating;this.edition=Objects.requireNonNull(edition);edition.attach(this);
    }
    public synchronized boolean isAvailable(){return circulating && state==CopyState.AVAILABLE;}
    public synchronized void setState(CopyState s){state=Objects.requireNonNull(s);}
    public String inventoryNo(){return inventoryNo;} public synchronized CopyState state(){return state;}
    public String location(){return location;} public boolean circulating(){return circulating;}
    public Edition edition(){return edition;}
}
