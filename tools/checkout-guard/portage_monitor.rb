# Optional Ruby client for the local observation worker. This never talks to
# ProveCart directly, reads an API key, or grants payment permission.
require "json"
require "socket"

module ProveCartPortageMonitor
  MAX_PACKET = 32_768
  PRIVATE_FIELDS = %w[buyer credential billing_address destinations
                      continue_url query codes image_url].freeze
  EVIDENCE_FIELDS = %w[
    request approved_quote checkout warnings merchant quantity item_id item_title store
    product_id title total currency status line_items unit_price totals requested discounts
    shipping id ucp version payment_handlers services capabilities map_order links expires_at
    payment fulfillment messages actions presentment_currency policies type amount display_text
    item price quantity_unit unit scale increment methods line_item_ids selected_destination_id
    groups options selected_option_id carrier earliest_fulfillment_time latest_fulfillment_time
    description instruments handlers handler_id display applied
  ].freeze

  def self.redact(value, budget = [1024], depth = 0)
    budget[0] -= 1
    raise RangeError, "monitor evidence exceeds local bounds" if budget[0].negative? || depth > 16
    case value
    when Hash
      value.each_with_object({}) do |(key, child), projection|
        budget[0] -= 1
        raise RangeError, "monitor evidence exceeds local bounds" if budget[0].negative?
        name = key.to_s
        if PRIVATE_FIELDS.include?(name)
          projection[name] = nil
        elsif %w[services capabilities payment_handlers].include?(name) && child.is_a?(Hash)
          # Only the registry's object shape is used by this pilot.
          projection[name] = {}
        elsif EVIDENCE_FIELDS.include?(name)
          projection[name] = redact(child, budget, depth + 1)
        else
          # Preserve an indication of unsupported structure, never its
          # potentially private field name or value.
          projection["__unsupported_field__"] = projection.fetch("__unsupported_field__", 0) + 1
        end
      end
    when Array
      value.map { |child| redact(child, budget, depth + 1) }
    when String
      raise RangeError, "monitor evidence exceeds local bounds" if value.bytesize > 8192
      value
    else
      value
    end
  end

  # Call only after native approval on the approved UCP snapshot. The
  # operator explicitly enables observation. Any return is local telemetry;
  # Portage must proceed according to its own approval and payment controls.
  def self.submit(socket_path:, state:, checkout:, mandate_id:, attempt_id:,
                  owner_enabled:, native_approved:, complete_one_time_direct_sale:)
    return :disabled unless owner_enabled == true
    return :unsupported unless native_approved == true && complete_one_time_direct_sale == true
    return :unavailable unless socket_path.is_a?(String) && !socket_path.empty?
    return :unsupported unless attempt_id.is_a?(String) && attempt_id.match?(/\A[a-zA-Z0-9_-]{1,120}\z/)
    directory = File.lstat(File.dirname(socket_path))
    target = File.lstat(socket_path)
    return :unavailable unless directory.directory? && directory.uid == Process.uid && (directory.mode & 0o077).zero?
    return :unavailable unless target.socket? && target.uid == Process.uid && (target.mode & 0o077).zero?
    projected_checkout = redact(checkout)
    if projected_checkout.is_a?(Hash) && projected_checkout["id"].is_a?(String) &&
       !projected_checkout["id"].strip.empty?
      projected_checkout["id"] = "local-checkout"
    end
    packet = JSON.generate({
      version: 1, state: redact(state), checkout: projected_checkout,
      mandate_id: mandate_id, attempt_id: attempt_id,
      native_approved: true, complete_one_time_direct_sale: true
    }) + "\n"
    return :unsupported if packet.bytesize > MAX_PACKET
    socket = Socket.new(Socket::AF_UNIX, Socket::SOCK_STREAM, 0)
    address = Socket.sockaddr_un(socket_path)
    return :unavailable unless socket.connect_nonblock(address, exception: false) == 0
    written = socket.write_nonblock(packet, exception: false)
    written == packet.bytesize ? :submitted : :unavailable
  rescue StandardError
    :unavailable
  ensure
    begin
      socket&.close
    rescue IOError, SystemCallError
      nil
    end
  end
end
