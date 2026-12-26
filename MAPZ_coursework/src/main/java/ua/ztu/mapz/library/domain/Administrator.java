package ua.ztu.mapz.library.domain;

import java.util.*;
public final class Administrator extends Person {
    private final String login;
    private final int accessLevel;
    private boolean active=true;
    private final Map<UUID,Person> directory;
    public Administrator(UUID id,String name,String email,String login,int accessLevel,Map<UUID,Person> directory){
        super(id,name,email,Set.of(Role.ADMINISTRATOR));this.login=login;this.accessLevel=accessLevel;this.directory=directory;
    }
    public void updatePerson(Person p){
        requireActive();Person target=Objects.requireNonNull(directory.get(p.id()),"Невідомий користувач");
        target.updateEmail(p.email());target.fullName=p.fullName();
    }
    public void setRoles(Person p,Set<Role> rs){requireActive();p.roles=Set.copyOf(rs);}
    public void block(Reader r,boolean value){requireActive();r.block(value);}
    private void requireActive(){if(!active || accessLevel<1)throw new TransitionRejectedException("Немає права адміністратора");}
    public String login(){return login;} public int accessLevel(){return accessLevel;} public boolean active(){return active;}
}
