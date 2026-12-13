package ua.ztu.mapz.library.application;

import java.util.concurrent.CompletableFuture;
import ua.ztu.mapz.library.domain.Notification.DeliveryCommand;
/** Зовнішній порт з №6; завершення майбутнього значення — callback поточної спроби. */
@FunctionalInterface
public interface MessageGateway { CompletableFuture<Boolean> submit(DeliveryCommand command); }
