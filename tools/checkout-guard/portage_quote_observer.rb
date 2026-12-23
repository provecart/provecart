# Optional adapter for an operator-owned Portage approved-quote workflow.
# The host supplies a trusted association to an independently created buyer
# mandate. This module neither registers a mandate nor changes native payment.
require "digest"
require "json"
require_relative "portage_monitor"

module ProveCartPortageQuoteObserver
  def self.submit(socket_path:, quote:, mandate_binding:, state:, checkout:, source:,
                  owner_enabled:, native_checkout_approved:, complete_one_time_direct_sale:)
    return :disabled unless owner_enabled == true
    return :unsupported unless source == "native_ucp" && native_checkout_approved == true
    return :unsupported unless complete_one_time_direct_sale == true
    return :unsupported unless quote.is_a?(Hash) && mandate_binding.is_a?(Hash)

    quote_id = quote["quote_id"]
    approved_at = quote["approved_at"]
    created_at = quote["created_at"]
    mandate_id = mandate_binding["mandate_id"]
    mandate_created_at = mandate_binding["mandate_created_at"]
    return :unsupported unless quote_id.is_a?(String) && quote_id.match?(/\Aqt_[0-9a-f]{12}\z/)
    return :unsupported unless quote["approved"] == true && quote["approved_by"] == "person" && quote["used_at"].nil?
    return :unsupported unless [created_at, approved_at, mandate_created_at].all? { |v| v.is_a?(Integer) && v.positive? }
    return :unsupported unless mandate_created_at <= created_at && created_at <= approved_at && approved_at <= Time.now.to_i
    return :unsupported unless mandate_id.is_a?(String) && !mandate_id.strip.empty?
    return :unsupported unless mandate_binding["quote_id"] == quote_id && mandate_binding["approved_at"] == approved_at

    approved_quote = state["approved_quote"]
    return :unsupported unless approved_quote.is_a?(Hash)
    expected = [quote["store"], quote["product_id"], quote["title"], quote["qty"], quote["total"], quote["currency"]]
    actual = approved_quote.values_at("store", "product_id", "title", "quantity", "total", "currency")
    return :unsupported unless JSON.generate(actual) == JSON.generate(expected)

    # One opaque namespace per native human approval and independently bound
    # mandate. Reuse the same key for retries. A changed cart must be rejected
    # or obtain a new quote/approval, never get a different key automatically.
    attempt_id = Digest::SHA256.hexdigest(JSON.generate([quote_id, approved_at, mandate_id]))
    ProveCartPortageMonitor.submit(
      socket_path: socket_path, state: state, checkout: checkout, mandate_id: mandate_id,
      attempt_id: attempt_id, owner_enabled: true, native_approved: true,
      complete_one_time_direct_sale: true
    )
  rescue StandardError
    :unavailable
  end
end
