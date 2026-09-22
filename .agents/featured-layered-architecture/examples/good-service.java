// ✅ GOOD — feature-specific service, constructor injection, @Transactional on service

@Service
@RequiredArgsConstructor
public class CreateOrderService {

    private final CreateOrderRepository orderRepository;
    private final InventoryService inventoryService;

    @Transactional
    public Order create(CreateOrderRequest request) {
        inventoryService.reserve(request.items());

        Order order = Order.create(request.customerEmail());

        request.items().forEach(item ->
            order.addItem(item.productId(), item.quantity()));

        return orderRepository.save(order);
    }
}