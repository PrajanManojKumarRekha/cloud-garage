// ❌ BAD — layering violations inside a feature service

@Service
public class CreateOrderService {

    @Autowired
    private OrderRepository orderRepository;     // field injection instead of constructor injection

    @Autowired
    private HttpServletRequest httpRequest;       // HTTP concern leaking into service layer

    public ResponseEntity<Order> createOrder(CreateOrderRequest request) { // returns HTTP type from service
        String token = httpRequest.getHeader("Authorization");             // service should not read HTTP headers

        if (request.getItems().isEmpty()) {
            return ResponseEntity.badRequest().build();                    // HTTP status handling belongs in controller
        }

        Order order = new Order();                                         // bypasses controlled factory/creation method
        order.setEmail(request.getEmail());
        order.setStatus("PENDING");                                        // raw string instead of enum/domain type

        Order saved = orderRepository.save(order);                         // write operation without @Transactional

        return ResponseEntity.ok(saved);                                   // returns JPA entity directly
    }
}