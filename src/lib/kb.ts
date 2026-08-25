export interface Policy {
  id: string;
  type: 'return' | 'refund' | 'shipping' | 'cancellation';
  title: string;
  content: string;
}

export interface BrandInfo {
  id: string;
  name: string;
  description: string;
  policies: Policy[];
}

export const BRANDS: BrandInfo[] = [
  {
    id: 'glow_organics',
    name: 'Glow Organics',
    description: 'Premium organic skincare brand focusing on natural beauty products.',
    policies: [
      {
        id: 'go_return',
        type: 'return',
        title: 'Return Policy',
        content: 'Returns must be initiated within 14 days of receiving your delivery. To be eligible for a return, skincare items must be completely unopened, unused, and in their original sealed packaging. The customer is responsible for covering return shipping costs.'
      },
      {
        id: 'go_refund',
        type: 'refund',
        title: 'Refund Policy',
        content: 'Refunds are processed back to the original payment method after the warehouse receives and inspects the returned products (typically takes 3-5 business days). For items that arrived damaged or broken, customers are eligible for a full refund or a free replacement without returning the items, provided they send clear photo proof of the damage within 48 hours of delivery.'
      },
      {
        id: 'go_shipping',
        type: 'shipping',
        title: 'Shipping Policy',
        content: 'Standard shipping within India takes 3-5 business days. Express shipping takes 1-2 business days. Shipping is free for all orders above ₹1,500. For orders below ₹1,500, a flat rate of ₹99 is charged.'
      },
      {
        id: 'go_cancellation',
        type: 'cancellation',
        title: 'Cancellation Policy',
        content: 'Orders can only be cancelled within 1 hour of placing them. Once an order is sent to our packaging facility (usually 1 hour after the order is confirmed), we can no longer process cancellations.'
      }
    ]
  },
  {
    id: 'hydroflask_india',
    name: 'HydroFlask India',
    description: 'Eco-friendly insulated stainless steel water bottles and flasks.',
    policies: [
      {
        id: 'hf_return',
        type: 'return',
        title: 'Return Policy',
        content: 'We offer a 30-day return policy for any unused flasks in their original condition and packaging. Return shipping is free of charge; we will provide a pre-paid shipping label upon request.'
      },
      {
        id: 'hf_refund',
        type: 'refund',
        title: 'Refund Policy',
        content: 'Refunds are processed to the original payment method within 7-10 business days of our warehouse receiving the returned flask. If your flask arrived broken, damaged, or dented, we will ship a replacement cap, accessory, or flask immediately for free if reported within 7 days of delivery. Photos of the damage are required, and you do not need to return the broken item.'
      },
      {
        id: 'hf_shipping',
        type: 'shipping',
        title: 'Shipping Policy',
        content: 'Standard shipping is free nationwide on all orders, with a delivery timeline of 5-7 business days. We currently do not offer express shipping services due to weight and volume limits.'
      },
      {
        id: 'hf_cancellation',
        type: 'cancellation',
        title: 'Cancellation & Modification Policy',
        content: 'Cancellations or modifications are permitted up to 12 hours after placing your order, or until the shipping tracking number is generated, whichever occurs first.'
      }
    ]
  },
  {
    id: 'purebrew_coffee',
    name: 'PureBrew Coffee',
    description: 'Gourmet freshly roasted coffee beans and brewing equipment.',
    policies: [
      {
        id: 'pb_return',
        type: 'return',
        title: 'Return Policy',
        content: 'Due to the perishable nature of coffee, we do not accept returns on any coffee beans (whole bean or ground). Coffee brewing equipment (such as grinders, French presses, scales) can be returned within 10 days of delivery if unused, clean, and in original packaging.'
      },
      {
        id: 'pb_refund',
        type: 'refund',
        title: 'Refund Policy',
        content: 'Refunds for eligible brewing equipment are processed within 5 business days of return receipt. If your coffee bean bag arrived torn or damaged, or if the roast is stale, we do not issue monetary refunds, but we will gladly ship a fresh replacement bag for free if reported with a photo within 3 days of delivery. Equipment damaged during transit will be replaced for free.'
      },
      {
        id: 'pb_shipping',
        type: 'shipping',
        title: 'Shipping & Delivery Policy',
        content: 'Standard shipping takes 2-4 business days. We roast coffee to order, so shipments go out within 24 hours of roasting. Shipping is free for orders over ₹999; orders below this threshold will carry a flat shipping charge of ₹75.'
      },
      {
        id: 'pb_cancellation',
        type: 'cancellation',
        title: 'Cancellation Policy',
        content: 'Because coffee beans are freshly roasted to order shortly after the order is received, cancellations are only accepted within 30 minutes of order placement.'
      }
    ]
  }
];

export function getBrandById(id: string): BrandInfo | undefined {
  return BRANDS.find((brand) => brand.id === id);
}

export function searchPolicies(brandId: string, query: string): Policy[] {
  const brand = getBrandById(brandId);
  if (!brand) return [];

  const lowerQuery = query.toLowerCase();

  // Perform a keyword-based context match (simulating vector semantic search)
  // If the query contains terms like 'return', 'send back', 'exchange', etc., return return policy
  // If query contains 'refund', 'money back', 'broken', 'damaged', 'faulty', 'replacement', return refund policy
  // If query contains 'shipping', 'delivery', 'arrive', 'delay', 'tracking', return shipping policy
  // If query contains 'cancel', 'stop order', 'change order', return cancellation policy

  const matches: Policy[] = [];
  
  const keywords = {
    return: ['return', 'exchange', 'send back', 'package', 'send it back', 'policy', 'return policy'],
    refund: ['refund', 'money', 'broken', 'damaged', 'dent', 'faulty', 'replacement', 'replace', 'shattered', 'cracked', 'leak', 'receipt', 'proof', 'photo'],
    shipping: ['ship', 'delivery', 'arrive', 'days', 'timeline', 'tracking', 'charge', 'postage', 'courier', 'standard', 'express'],
    cancellation: ['cancel', 'stop', 'modify', 'change order', 'cancellation']
  };

  // Check each policy type
  for (const policy of brand.policies) {
    const type = policy.type;
    const searchTerms = keywords[type] || [];
    const hasKeyword = searchTerms.some(term => lowerQuery.includes(term));
    
    if (hasKeyword) {
      matches.push(policy);
    }
  }

  // Fallback: If no direct matches, return return and refund policies as they are most common
  if (matches.length === 0) {
    const returnPolicy = brand.policies.find(p => p.type === 'return');
    const refundPolicy = brand.policies.find(p => p.type === 'refund');
    if (returnPolicy) matches.push(returnPolicy);
    if (refundPolicy) matches.push(refundPolicy);
  }

  return matches;
}
