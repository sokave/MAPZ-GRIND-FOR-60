package ua.ztu.mapz.library.domain;

import java.util.*;
public abstract class Person {
    protected final UUID id;
    protected String fullName;
    protected String email;
    protected Set<Role> roles;
    protected Person(UUID id, String fullName, String email, Set<Role> roles) {
        this.id=Objects.requireNonNull(id); this.fullName=Objects.requireNonNull(fullName);
        updateEmail(email); this.roles=Set.copyOf(roles);
    }
    public String contacts() { return fullName+" <"+email+">"; }
    public void updateEmail(String mail) {
        if(mail==null || !mail.contains("@")) throw new IllegalArgumentException("Некоректна адреса");
        email=mail.strip();
    }
    public UUID id(){return id;} public String fullName(){return fullName;}
    public String email(){return email;} public Set<Role> roles(){return roles;}
}
