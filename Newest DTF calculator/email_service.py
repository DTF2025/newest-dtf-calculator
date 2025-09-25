import smtplib
import os as os_module
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.mime.application import MIMEApplication
from datetime import datetime
import logging
import pytz

def send_quote_notification(quote_data, customer_info, quote_type="Customer"):
    """Send email notification when a quote is submitted"""
    try:
        # Create local reference to avoid any shadowing issues
        # Module-level os_module already available
        
        # Email configuration - will be set via environment variables
        smtp_server = os_module.environ.get('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os_module.environ.get('SMTP_PORT', '587'))
        sender_email = os_module.environ.get('SENDER_EMAIL')
        sender_password = os_module.environ.get('SENDER_PASSWORD') 
        recipient_email = os_module.environ.get('NOTIFICATION_EMAIL')
        
        # Check if email is configured
        if not all([sender_email, sender_password, recipient_email]):
            logging.warning("Email not configured - saving quote to log file instead")
            save_quote_to_file(quote_data, customer_info, quote_type)
            return False
        
        # Ensure types are correct for SMTP login
        if not isinstance(sender_email, str) or not isinstance(sender_password, str):
            logging.warning("Invalid email credentials - saving quote to log file instead")
            save_quote_to_file(quote_data, customer_info, quote_type)
            return False
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = f"New {quote_type} Quote Submitted - {customer_info.get('name', 'Unknown')}"
        
        # Create email body
        body = create_quote_email_body(quote_data, customer_info, quote_type)
        msg.attach(MIMEText(body, 'html'))
        
        # Attach image files if they exist in quote data
        if quote_data and 'uploaded_files' in quote_data:
            files_list = quote_data['uploaded_files']
            if isinstance(files_list, list):
                for file_path in files_list:
                    if os_module.path.exists(file_path):
                        filename = file_path.split('/')[-1]
                        # Extract original filename from UUID format
                        if '_' in filename:
                            original_filename = '_'.join(filename.split('_')[1:])
                        else:
                            original_filename = filename
                        
                        # Check if it's an image file or document
                        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
                        document_extensions = ['.pdf', '.doc', '.docx', '.txt']
                        is_image = any(original_filename.lower().endswith(ext) for ext in image_extensions)
                        is_document = any(original_filename.lower().endswith(ext) for ext in document_extensions)
                        
                        if is_image:
                            try:
                                with open(file_path, 'rb') as f:
                                    img_data = f.read()
                                
                                # Determine MIME type
                                if original_filename.lower().endswith(('.jpg', '.jpeg')):
                                    mime_type = 'image/jpeg'
                                elif original_filename.lower().endswith('.png'):
                                    mime_type = 'image/png'
                                elif original_filename.lower().endswith('.gif'):
                                    mime_type = 'image/gif'
                                else:
                                    mime_type = 'image/png'  # default
                                
                                img_attachment = MIMEImage(img_data)
                                img_attachment.add_header('Content-Disposition', f'attachment; filename="{original_filename}"')
                                msg.attach(img_attachment)
                                print(f"DEBUG: Attached image {original_filename} to email")
                            except Exception as e:
                                print(f"DEBUG: Could not attach as image {original_filename}: {e}")
                                # Fallback: Attach as regular file if image processing fails
                                try:
                                    with open(file_path, 'rb') as f:
                                        file_data = f.read()
                                    
                                    file_attachment = MIMEApplication(file_data)
                                    file_attachment.add_header('Content-Disposition', f'attachment; filename="{original_filename}"')
                                    msg.attach(file_attachment)
                                    print(f"DEBUG: Attached as regular file {original_filename} to email (fallback)")
                                except Exception as e2:
                                    logging.error(f"Complete failure to attach {original_filename}: {e2}")
                        elif is_document:
                            # Attach document files with proper MIME type
                            try:
                                with open(file_path, 'rb') as f:
                                    file_data = f.read()
                                
                                if original_filename.lower().endswith('.pdf'):
                                    file_attachment = MIMEApplication(file_data, _subtype='pdf')
                                else:
                                    file_attachment = MIMEApplication(file_data)
                                
                                file_attachment.add_header('Content-Disposition', f'attachment; filename="{original_filename}"')
                                msg.attach(file_attachment)
                                logging.info(f"Attached document {original_filename} to email")
                            except Exception as e:
                                logging.error(f"Could not attach document {original_filename}: {e}")
                        else:
                            # Attach other files as application/octet-stream
                            try:
                                with open(file_path, 'rb') as f:
                                    file_data = f.read()
                                
                                file_attachment = MIMEApplication(file_data)
                                file_attachment.add_header('Content-Disposition', f'attachment; filename="{original_filename}"')
                                msg.attach(file_attachment)
                                print(f"DEBUG: Attached file {original_filename} to email")
                            except Exception as e:
                                print(f"DEBUG: Could not attach file {original_filename}: {e}")
        
        # Send email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        
        logging.info(f"Quote notification sent successfully for {customer_info.get('name')}")
        return True
        
    except Exception as e:
        logging.error(f"Failed to send email notification: {e}")
        # Fallback to file logging
        save_quote_to_file(quote_data, customer_info, quote_type)
        return False


def send_order_status_notification(order, old_status=None):
    """
    Send order status update notification to customer
    """
    logging.info(f"Sending order status notification - Order: {order.order_number}, Status: {order.status}")
    
    try:
        # Email configuration
        smtp_server = os_module.environ.get('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os_module.environ.get('SMTP_PORT', '587'))
        sender_email = os_module.environ.get('SENDER_EMAIL')
        sender_password = os_module.environ.get('SENDER_PASSWORD')
        
        # Check if email is configured
        if not all([sender_email, sender_password]):
            logging.warning("Email not configured - cannot send order notification")
            return False
            
        # Get customer email
        customer_email = order.customer.email
        if not customer_email:
            logging.warning(f"No customer email for order {order.order_number}")
            return False
        
        # Create status-specific email content
        subject, html_body = _create_order_status_email(order, old_status)
        
        # Create message with headers to help bypass iCloud filtering
        msg = MIMEMultipart('alternative')
        msg['From'] = f"DTF Designs <{sender_email}>"
        msg['To'] = customer_email
        msg['Subject'] = subject
        msg['Reply-To'] = sender_email
        msg['Return-Path'] = sender_email
        msg['Message-ID'] = f"<{order.order_number}-{hash(customer_email)}@dtfdesigns.com>"
        
        # Add HTML content
        html_part = MIMEText(html_body, 'html')
        msg.attach(html_part)
        
        # Send email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(str(sender_email), str(sender_password))
            server.send_message(msg)
        
        logging.info(f"Order status notification sent successfully to {customer_email}")
        
        # Also save email to file as backup
        _save_email_to_file(order, subject, html_body, customer_email)
        return True
        
    except Exception as e:
        logging.error(f"Failed to send order status notification: {str(e)}")
        # Save to file when email fails
        try:
            customer_email = order.customer.email or "unknown@email.com"
        except:
            customer_email = "unknown@email.com"
        subject, html_body = _create_order_status_email(order, old_status)
        _save_email_to_file(order, subject, html_body, customer_email, error=str(e))
        return False


def _save_email_to_file(order, subject, body, recipient_email, error=None):
    """Save email content to file for backup/debugging"""
    try:
        from datetime import datetime
        
        # Create emails directory
        email_dir = 'customer_emails'
        os_module.makedirs(email_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{email_dir}/order_{order.order_number}_{timestamp}.html"
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"<!-- EMAIL BACKUP -->\n")
            f.write(f"<!-- Order: {order.order_number} -->\n")
            f.write(f"<!-- Recipient: {recipient_email} -->\n")
            f.write(f"<!-- Subject: {subject} -->\n")
            if error:
                f.write(f"<!-- ERROR: {error} -->\n")
            f.write(f"<!-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} -->\n\n")
            f.write(body)
            
        logging.info(f"Email content saved to {filename}")
        
    except Exception as e:
        logging.error(f"Failed to save email to file: {e}")


def _create_order_status_email(order, old_status=None):
    """
    Create status-specific email content for order notifications
    """
    status_configs = {
        'confirmed': {
            'subject': f'Order Confirmed - #{order.order_number}',
            'title': '✅ Order Confirmed!',
            'message': 'Great news! Your order has been confirmed and is scheduled for production.',
            'next_step': 'We\'ll notify you when production begins.',
            'color': '#28a745'
        },
        'in_production': {
            'subject': f'Production Started - #{order.order_number}',
            'title': '🔧 Production Started!',
            'message': 'We\'ve started working on your order! Our team is now producing your items.',
            'next_step': 'We\'ll let you know when your order is ready for pickup.',
            'color': '#ffc107'
        },
        'ready': {
            'subject': f'Order Ready for Pickup - #{order.order_number}',
            'title': '🎉 Your Order is Ready!',
            'message': 'Excellent! Your order is complete and ready for pickup.',
            'next_step': 'Please contact us to schedule pickup at your convenience.',
            'color': '#17a2b8'
        },
        'completed': {
            'subject': f'Order Complete - #{order.order_number}',
            'title': '✨ Thank You!',
            'message': 'Your order has been completed successfully. Thank you for choosing DTF Designs!',
            'next_step': 'We appreciate your business and look forward to serving you again.',
            'color': '#28a745'
        }
    }
    
    config = status_configs.get(order.status, status_configs['confirmed'])
    
    # Format order total
    formatted_total = f"${order.total_amount:.2f}"
    
    # Get quote details
    quote = order.quote
    
    # Extract quantity from product_details JSON
    quantity = "Unknown quantity"
    if quote.product_details:
        # Try different quantity field names based on category
        if 'qty' in quote.product_details:
            quantity = f"{quote.product_details['qty']} units"
        elif 'quantity' in quote.product_details:
            quantity = f"{quote.product_details['quantity']} units"
        else:
            # For apparel, count total items
            total_qty = 0
            for key, value in quote.product_details.items():
                if key.startswith('items-') and key.endswith('-qty'):
                    try:
                        total_qty += int(value)
                    except (ValueError, TypeError):
                        pass
            if total_qty > 0:
                quantity = f"{total_qty} items"
    
    quote_details = f"{quote.category}: {quantity}"
    
    # Format estimated completion if available
    completion_info = ""
    if order.estimated_completion:
        try:
            # Convert to Eastern Time for display
            from datetime import timezone, timedelta
            eastern = timezone(timedelta(hours=-5))  # EST (adjust for DST as needed)
            local_time = order.estimated_completion.replace(tzinfo=timezone.utc).astimezone(eastern)
            formatted_date = local_time.strftime('%B %d, %Y at %I:%M %p EST')
            completion_info = f"<p><strong>Estimated Completion:</strong> {formatted_date}</p>"
        except:
            pass
    
    # Production notes if available
    notes_info = ""
    if order.production_notes and order.production_notes.strip():
        notes_info = f"<p><strong>Production Update:</strong> {order.production_notes}</p>"
    
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; }}
            .header {{ background: {config['color']}; color: white; padding: 20px; text-align: center; }}
            .content {{ padding: 30px; }}
            .order-info {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; }}
            .footer {{ background: #343a40; color: white; padding: 20px; text-align: center; }}
            .status-badge {{ display: inline-block; background: {config['color']}; color: white; padding: 8px 16px; border-radius: 20px; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>{config['title']}</h1>
                <h2>DTF Designs</h2>
            </div>
            
            <div class="content">
                <p>Hello {order.customer.name},</p>
                
                <p>{config['message']}</p>
                
                <div class="order-info">
                    <h3>Order Details</h3>
                    <p><strong>Order Number:</strong> {order.order_number}</p>
                    <p><strong>Status:</strong> <span class="status-badge">{order.status.title().replace('_', ' ')}</span></p>
                    <p><strong>Product:</strong> {quote_details}</p>
                    <p><strong>Total Amount:</strong> {formatted_total}</p>
                    {completion_info}
                    {notes_info}
                </div>
                
                <p><strong>What's Next:</strong> {config['next_step']}</p>
                
                <p>If you have any questions, please don't hesitate to contact us!</p>
            </div>
            
            <div class="footer">
                <p><strong>DTF Designs</strong></p>
                <p>Email: dtfdesigns2023@gmail.com</p>
                <p>Thank you for your business!</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return config['subject'], html_body

def normalize_quote_payload(quote_data):
    """
    Normalize quote data structure to extract consistent pricing_data, form_data, and calculator type
    Handles both direct quote data and nested partner order structure
    """
    # Extract pricing_data from nested structure for partner orders
    pricing_data = quote_data.get('quote_details', quote_data)
    
    # Extract form_data from multiple possible locations
    form_data = quote_data.get('form_data', pricing_data.get('form_data', {}))
    
    # Determine calculator type with robust fallbacks
    calculator_type = (
        quote_data.get('calculator_type') or  # Check top-level first
        (form_data or {}).get('calculator_type') or
        (form_data or {}).get('category') or
        (pricing_data or {}).get('category') or
        (pricing_data or {}).get('calculator') or ''
    ).strip().lower()
    
    # Map common variants to standard names
    calculator_mapping = {
        'banners': 'banner',
        'banner': 'banner',
        'stickers': 'sticker',
        'sticker': 'sticker', 
        'yard signs': 'yard-signs',
        'yard_signs': 'yard-signs',
        'yard-signs': 'yard-signs',
        'posters': 'poster',
        'poster': 'poster',
        'apparel': 'apparel'
    }
    calculator_type = calculator_mapping.get(calculator_type, calculator_type)
    
    # Normalize product-specific fields
    normalized_fields = {}
    merged_data = {}
    merged_data.update(pricing_data)
    merged_data.update(form_data)
    
    # For banners, parse banner_size into dimensions
    if calculator_type == 'banner':
        banner_size = merged_data.get('banner_size', '')
        if banner_size and 'x' in str(banner_size):
            try:
                # Clean and parse banner size (handle spaces, "in" suffix, decimals)
                size_str = str(banner_size).replace('in', '').replace(' ', '').lower()
                width, height = size_str.split('x')
                normalized_fields['width_inches'] = float(width.strip())
                normalized_fields['height_inches'] = float(height.strip())
            except:
                # If parsing fails, try to extract numbers
                import re
                numbers = re.findall(r'\d+(?:\.\d+)?', str(banner_size))
                if len(numbers) >= 2:
                    normalized_fields['width_inches'] = float(numbers[0])
                    normalized_fields['height_inches'] = float(numbers[1])
        
        # Normalize other banner fields
        normalized_fields['material'] = merged_data.get('material') or merged_data.get('media_name', '')
        normalized_fields['grommets'] = merged_data.get('grommets', '0')
        normalized_fields['coverage'] = merged_data.get('coverage', '')
        normalized_fields['quantity'] = merged_data.get('qty') or merged_data.get('quantity', '1')
        normalized_fields['sides'] = merged_data.get('sides', '1')
        normalized_fields['hem_opt'] = merged_data.get('hem_opt', '')
        normalized_fields['rush'] = merged_data.get('rush', '')
    
    return pricing_data, form_data, calculator_type, normalized_fields

def create_quote_email_body(quote_data, customer_info, quote_type):
    """Create formatted HTML email body with quote details"""
    
    # Use normalized data structure for consistent handling
    pricing_data, form_data, calculator_type, normalized_fields = normalize_quote_payload(quote_data)
    
    # Format pricing information - prioritize totals.quoted_price for accurate discount pricing
    total_price = 0
    if 'totals' in pricing_data and 'quoted_price' in pricing_data['totals']:
        total_price = pricing_data['totals']['quoted_price']
    elif 'quoted_price' in pricing_data:
        total_price = pricing_data.get('quoted_price', 0)
    elif 'total' in pricing_data:
        total_price = pricing_data.get('total', 0)
    elif 'total_cost' in pricing_data:  # Partner order structure
        total_price = pricing_data.get('total_cost', 0)
    
    
    # Extract customer data from correct field names
    customer_name = customer_info.get('name') or customer_info.get('customer_name', 'Not provided')
    customer_email = customer_info.get('email') or customer_info.get('customer_email', 'Not provided')  
    customer_phone = customer_info.get('phone') or customer_info.get('customer_phone', 'Not provided')
    customer_company = customer_info.get('company') or customer_info.get('customer_company', 'Not provided')
    
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
            <h2 style="color: #d32f2f; text-align: center;">🚨 New {quote_type} Quote Submitted</h2>
            
            {"" if quote_type != "Partner" else '''
            <div style="background-color: #1976d2; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; text-align: center;">
                <h3 style="margin: 0; color: white;">🤝 PARTNER WHOLESALE ACCOUNT</h3>
                <p style="margin: 5px 0; font-size: 14px;">This quote includes automatic 20% partner discount pricing</p>
            </div>
            '''}
            
            <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <h3 style="margin-top: 0; color: #1976d2;">{"Partner" if quote_type == "Partner" else "Customer"} Information</h3>
                <p><strong>Name:</strong> {customer_name}</p>
                <p><strong>Email:</strong> {customer_email}</p>
                <p><strong>Phone:</strong> {customer_phone}</p>
                <p><strong>Company:</strong> {customer_company}</p>
                <p><strong>Account Type:</strong> <span style="{"color: #1976d2; font-weight: bold;" if quote_type == "Partner" else ""}">{quote_type}{"" if quote_type != "Partner" else " (Wholesale Pricing)"}</span></p>
                <p><strong>Date:</strong> {datetime.now(pytz.timezone('US/Eastern')).strftime('%B %d, %Y')}</p>
            </div>
            
            <div style="background-color: #e8f5e8; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <h3 style="margin-top: 0; color: #388e3c;">Quote Summary</h3>
                {format_pricing_breakdown(pricing_data)}
            </div>
            
            <div style="background-color: #fff3e0; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <h3 style="margin-top: 0; color: #f57c00;">Product Details</h3>
                {format_product_details(quote_data, pricing_data, form_data, calculator_type, normalized_fields)}
            </div>
            
            {format_extra_charges(pricing_data)}
            
            <div style="text-align: center; margin: 30px 0;">
                <p style="color: #666; font-style: italic;">
                    Log into your admin panel to view full details and approve this quote.
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_body

def format_extra_charges(quote_data):
    """Format extra charges like rush fees for email display"""
    extra_charges = quote_data.get('extra_charges', [])
    
    if not extra_charges:
        return ""  # No extra charges to display
    
    charges_html = ""
    for charge in extra_charges:
        charges_html += f"""
        <tr style="background-color: #fff;">
            <td style="padding: 8px; border-bottom: 1px solid #ddd;">{charge.get('name', 'Extra Charge')}:</td>
            <td style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd; color: #ff5722;">+${charge.get('fee', 0):.2f}</td>
        </tr>
        """
    
    return f"""
    <div style="background-color: #ffebee; padding: 15px; border-radius: 5px; margin: 20px 0;">
        <h3 style="margin-top: 0; color: #d32f2f;">⚡ Extra Charges</h3>
        <table style="width: 100%; border-collapse: collapse; margin: 10px 0;">
            {charges_html}
        </table>
        <p style="margin: 10px 0 0 0; color: #666; font-size: 14px;"><em>Extra charges are applied after any discounts.</em></p>
    </div>
    """

def format_pricing_breakdown(quote_data):
    """Format pricing breakdown including partner discounts and regular discounts"""
    
    # Check if this is a partner quote with detailed pricing breakdown
    if 'original_cost' in quote_data and 'savings' in quote_data:
        # Partner pricing breakdown
        original_cost = quote_data['original_cost']
        savings = quote_data['savings']
        total_cost = quote_data.get('total_cost', quote_data.get('totals', {}).get('quoted_price', 0))
        suggested_retail = quote_data.get('suggested_retail', original_cost)
        partner_discount = quote_data.get('partner_discount', 20)
        
        partner_html = f"""
        <div style="border: 2px solid #1976d2; border-radius: 8px; padding: 15px; background-color: #e3f2fd;">
            <h4 style="color: #1976d2; margin: 0 0 10px 0; font-size: 18px;">🤝 PARTNER WHOLESALE PRICING</h4>
            <p style="margin: 5px 0; color: #333;">
                <strong>Automatic 20% wholesale discount applied</strong>
            </p>
            <table style="width: 100%; border-collapse: collapse; margin: 10px 0;">
                <tr style="background-color: #fff;">
                    <td style="padding: 8px; border-bottom: 1px solid #ddd;">Retail Price:</td>
                    <td style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd; text-decoration: line-through; color: #999;">${original_cost:.2f}</td>
                </tr>
                <tr style="background-color: #f9f9f9;">
                    <td style="padding: 8px; border-bottom: 1px solid #ddd; color: #388e3c;"><strong>Partner Discount ({partner_discount}%):</strong></td>
                    <td style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd; color: #388e3c;"><strong>-${savings:.2f}</strong></td>
                </tr>
                <tr style="background-color: #e8f5e8; font-weight: bold;">
                    <td style="padding: 12px; font-size: 18px; color: #2e7d32;">🎉 YOUR PARTNER PRICE:</td>
                    <td style="padding: 12px; text-align: right; font-size: 16px; color: #2e7d32;">${total_cost:.2f}</td>
                </tr>
                <tr style="background-color: #fff3e0;">
                    <td style="padding: 8px; color: #1976d2;"><strong>💡 Suggested Retail Price:</strong></td>
                    <td style="padding: 8px; text-align: right; color: #1976d2;"><strong>${suggested_retail:.2f}</strong></td>
                </tr>
            </table>
        </div>
        """
        
        # Add extra charges if any
        if quote_data.get('extra_charges'):
            partner_html += "<p style='margin: 10px 0;'><strong>Additional Charges:</strong></p><ul>"
            for charge in quote_data['extra_charges']:
                partner_html += f"<li>{charge['name']}: <span style=\"color: #f57c00;\">+${charge['fee']}</span></li>"
            partner_html += "</ul>"
        
        return partner_html
    
    # Extract pricing info from totals if available
    totals = quote_data.get('totals', {})
    discount_applied = quote_data.get('discount_applied', False)
    
    if discount_applied and 'original_price' in totals and 'discount_amount' in totals:
        # Show discount breakdown
        original_price = totals.get('original_price', 0)
        discount_amount = totals.get('discount_amount', 0)
        quoted_price = totals.get('quoted_price', 0)
        discount_code = quote_data.get('discount_code', 'DISCOUNT')
        discount_percentage = quote_data.get('discount_percentage', 0)
        
        return f"""
        <div style="border: 2px solid #4caf50; border-radius: 8px; padding: 15px; background-color: #f1f8e9;">
            <h4 style="color: #2e7d32; margin: 0 0 10px 0; font-size: 18px;">🎉 DISCOUNT APPLIED!</h4>
            <p style="margin: 5px 0; color: #333;">
                <strong>Special Discount Applied:</strong> {discount_percentage}% off
            </p>
            <table style="width: 100%; border-collapse: collapse; margin: 10px 0;">
                <tr style="background-color: #fff;">
                    <td style="padding: 8px; border-bottom: 1px solid #ddd;">Original Price:</td>
                    <td style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd; text-decoration: line-through; color: #999;">${original_price:.2f}</td>
                </tr>
                <tr style="background-color: #f9f9f9;">
                    <td style="padding: 8px; border-bottom: 1px solid #ddd; color: #4caf50;"><strong>Discount Applied:</strong></td>
                    <td style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd; color: #4caf50;"><strong>-${discount_amount:.2f}</strong></td>
                </tr>
                <tr style="background-color: #e8f5e8; font-weight: bold;">
                    <td style="padding: 12px; font-size: 18px; color: #2e7d32;">DISCOUNTED SUBTOTAL:</td>
                    <td style="padding: 12px; text-align: right; font-size: 16px; color: #2e7d32;">${quoted_price:.2f}</td>
                </tr>
            </table>
        </div>
        """
    else:
        # Regular pricing display
        total_price = quote_data.get('total', 0)
        if total_price == 0 and 'totals' in quote_data:
            total_price = totals.get('quoted_price', 0)
        
        return f"""
        <p style="font-size: 24px; font-weight: bold; color: #d32f2f; margin: 0;">
            Total: ${total_price:.2f}
        </p>
        """

def format_product_details(quote_data, pricing_data, form_data, calculator_type, normalized_fields=None):
    """
    Format product details from normalized quote data
    Handles each calculator type with specific field extraction
    """
    details = []
    
    # Map calculator types to display names
    calculator_to_category = {
        'banner': 'Banner',
        'sticker': 'Stickers', 
        'apparel': 'Apparel',
        'poster': 'Poster',
        'yard-signs': 'Yard Sign'
    }
    
    # Determine product category
    product_category = None
    if 'category' in quote_data:
        product_category = quote_data['category']
    elif calculator_type:
        product_category = calculator_to_category.get(calculator_type, calculator_type.title())
    elif 'category' in pricing_data:
        product_category = pricing_data['category']
    
    if product_category:
        details.append(f"<p><strong>Product Type:</strong> {product_category}</p>")
    
    # Merge all data sources for field extraction (normalized_fields takes priority)
    merged_data = {}
    merged_data.update(pricing_data)
    merged_data.update(form_data)
    if normalized_fields:
        merged_data.update(normalized_fields)
    
    # Handle each calculator type with specific field extraction
    if calculator_type == 'apparel' or product_category == 'Apparel':
        details.append(_format_apparel_details(merged_data))
    
    elif calculator_type == 'banner' or product_category == 'Banner':
        details.append(_format_banner_details(merged_data))
    
    elif calculator_type == 'sticker' or product_category == 'Stickers':
        details.append(_format_sticker_details(merged_data))
    
    elif calculator_type == 'poster' or product_category == 'Poster':
        details.append(_format_poster_details(merged_data))
    
    elif calculator_type == 'yard-signs' or product_category == 'Yard Sign':
        details.append(_format_yard_sign_details(merged_data))
    
    else:
        # Fallback: render remaining key-value pairs
        details.append(_format_fallback_details(merged_data))
    
    # Show uploaded files if any
    if 'uploaded_files' in quote_data and quote_data['uploaded_files']:
        details.append(_format_uploaded_files(quote_data['uploaded_files']))
    
    return ''.join(details) if details else "<p>Product details will be available in the admin panel.</p>"

def _format_apparel_details(data):
    """Format apparel-specific details"""
    details = ["<h4 style='color: #388e3c; margin: 10px 0;'>📦 Apparel Order Details</h4>"]
    
    # Look for apparel items in the form data
    apparel_items = []
    for key, value in data.items():
        if key.startswith('items-') and key.endswith('-garment'):
            item_index = key.split('-')[1]
            garment = value
            size = data.get(f'items-{item_index}-size', 'Not specified')
            qty = data.get(f'items-{item_index}-qty', '0')
            extras = data.get(f'items-{item_index}-extras', '0')
            
            apparel_items.append({
                'garment': garment,
                'size': size,
                'qty': qty,
                'extras': extras
            })
    
    if apparel_items:
        details.append("""
        <table style="width: 100%; border-collapse: collapse; margin: 10px 0; border: 1px solid #ddd;">
            <tr style="background-color: #f5f5f5;">
                <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Garment</th>
                <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Size</th>
                <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Quantity</th>
                <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Extra Designs</th>
            </tr>
        """)
        
        for item in apparel_items:
            details.append(f"""
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><strong>{item['garment']}</strong></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{item['size']}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{item['qty']}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{item['extras'] if int(item['extras']) > 0 else '-'}</td>
            </tr>
            """)
        
        details.append("</table>")
    
    # Add production time and notes
    if data.get('rush'):
        details.append(f"<p><strong>Production Time:</strong> {data['rush']}</p>")
    
    if data.get('notes'):
        details.append(f"<p><strong>Special Instructions:</strong> {data['notes']}</p>")
    
    return ''.join(details)

def _format_banner_details(data):
    """Format banner-specific details"""
    details = ["<h4 style='color: #388e3c; margin: 10px 0;'>🏷️ Banner Order Details</h4>"]
    
    # Create table for banner details
    details.append("""
    <table style="width: 100%; border-collapse: collapse; margin: 10px 0; border: 1px solid #ddd;">
        <tr style="background-color: #f5f5f5;">
            <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Detail</th>
            <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Value</th>
        </tr>
    """)
    
    # Material name
    media_name = data.get('media_name')
    if media_name:
        material_names = {
            'alpha': 'ALPHA Premium Matte Frontlit Banner 13oz',
            'jetflex': 'JetFlex® FL Gloss White 13oz'
        }
        material_display = material_names.get(media_name, media_name)
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Material</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{material_display}</td>
        </tr>
        """)
    
    # Dimensions
    width = data.get('width_in')
    height = data.get('height_in')
    if width and height:
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Dimensions</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{width}" × {height}"</td>
        </tr>
        """)
    
    # Banner size if available
    banner_size = data.get('banner_size')
    if banner_size and banner_size != 'custom':
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Banner Size</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{banner_size}</td>
        </tr>
        """)
    
    # Quantity
    qty = data.get('qty')
    if qty:
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Quantity</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{qty}</td>
        </tr>
        """)
    
    # Print sides
    sides = data.get('sides')
    if sides:
        sides_display = "Single-sided" if str(sides) == "1" else "Double-sided"
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Print Sides</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{sides_display}</td>
        </tr>
        """)
    
    # Coverage level
    coverage = data.get('coverage')
    if coverage:
        coverage_names = {
            'Light': 'Light Coverage', 'Medium': 'Medium Coverage', 'Heavy': 'Heavy Coverage',
            'low': 'Light Coverage', 'medium': 'Medium Coverage', 'high': 'Heavy Coverage'
        }
        coverage_display = coverage_names.get(coverage, coverage)
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Ink Coverage</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{coverage_display}</td>
        </tr>
        """)
    
    # Grommets
    grommets = data.get('grommets')
    if grommets and str(grommets) != '0':
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Grommets</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{grommets} grommets</td>
        </tr>
        """)
    
    # Hem options
    hem_opt = data.get('hem_opt')
    if hem_opt and hem_opt != 'None':
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Hem/Reinforcement</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{hem_opt}</td>
        </tr>
        """)
    
    # Production time
    rush = data.get('rush')
    if rush:
        rush_names = {'Standard': 'Standard (3-5 days)', 'Rush': 'Rush (1-2 days) +25%'}
        production_time = rush_names.get(rush, rush)
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Production Time</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{production_time}</td>
        </tr>
        """)
    
    details.append("</table>")
    
    # Add notes if any
    notes = data.get('notes')
    if notes:
        details.append(f"<p><strong>Special Instructions:</strong> {notes}</p>")
    
    return ''.join(details)

def _format_sticker_details(data):
    """Format sticker-specific details"""
    details = ["<h4 style='color: #388e3c; margin: 10px 0;'>🏷️ Sticker Order Details</h4>"]
    
    # Look up real names from database with proper app context
    try:
        from app import app, StickerMaterial, StickerSize, StickerShape, StickerFinish
        with app.app_context():
            
            material_id = data.get('material_id')
            if material_id:
                material = StickerMaterial.query.get(material_id)
                material_name = material.name if material else f"Material ID {material_id}"
                details.append(f"<p><strong>Material:</strong> {material_name}</p>")
                
            size_id = data.get('size_id')
            if size_id:
                size = StickerSize.query.get(size_id)
                size_name = size.name if size else f"Size ID {size_id}"
                details.append(f"<p><strong>Size:</strong> {size_name}</p>")
                
            shape_id = data.get('shape_id')
            if shape_id:
                shape = StickerShape.query.get(shape_id)
                shape_name = shape.name if shape else f"Shape ID {shape_id}"
                details.append(f"<p><strong>Shape:</strong> {shape_name}</p>")
                
            finish_id = data.get('finish_id')
            if finish_id:
                finish = StickerFinish.query.get(finish_id)
                finish_name = finish.name if finish else f"Finish ID {finish_id}"
                details.append(f"<p><strong>Finish:</strong> {finish_name}</p>")
    except Exception as e:
        # Fallback to IDs if database lookup fails
        material_id = data.get('material_id')
        if material_id:
            details.append(f"<p><strong>Material ID:</strong> {material_id}</p>")
        size_id = data.get('size_id')
        if size_id:
            details.append(f"<p><strong>Size ID:</strong> {size_id}</p>")
    
    # Quantity
    qty = data.get('qty')
    if qty:
        details.append(f"<p><strong>Quantity:</strong> {qty} pieces</p>")
    
    # Notes
    notes = data.get('notes')
    if notes:
        details.append(f"<p><strong>Notes:</strong> {notes}</p>")
    
    return ''.join(details)

def _format_poster_details(data):
    """Format poster-specific details"""
    details = ["<h4 style='color: #388e3c; margin: 10px 0;'>📄 Poster Order Details</h4>"]
    
    # Basic poster details
    if data.get('size'):
        details.append(f"<p><strong>Size:</strong> {data['size']}</p>")
    
    if data.get('material'):
        details.append(f"<p><strong>Material:</strong> {data['material']}</p>")
    
    if data.get('qty'):
        details.append(f"<p><strong>Quantity:</strong> {data['qty']}</p>")
    
    if data.get('lamination'):
        details.append(f"<p><strong>Lamination:</strong> {data['lamination']}</p>")
    
    if data.get('notes'):
        details.append(f"<p><strong>Notes:</strong> {data['notes']}</p>")
    
    return ''.join(details)

def _format_yard_sign_details(data):
    """Format yard sign-specific details with COMPLETE information"""
    details = ["<h4 style='color: #388e3c; margin: 10px 0;'>🏡 24×18\" Double-Sided Yard Signs</h4>"]
    
    # Create detailed table for yard sign information
    details.append("""
    <table style="width: 100%; border-collapse: collapse; margin: 10px 0; border: 1px solid #ddd;">
        <tr style="background-color: #f5f5f5;">
            <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Detail</th>
            <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Value</th>
        </tr>
    """)
    
    # Product type
    details.append(f"""
    <tr>
        <td style="padding: 8px; border: 1px solid #ddd;"><strong>Product</strong></td>
        <td style="padding: 8px; border: 1px solid #ddd;">24" × 18" Double-Sided Yard Signs (4mm Corrugated Plastic)</td>
    </tr>
    """)
    
    # Quantity
    quantity = data.get('qty', 'Not specified')
    details.append(f"""
    <tr>
        <td style="padding: 8px; border: 1px solid #ddd;"><strong>Quantity</strong></td>
        <td style="padding: 8px; border: 1px solid #ddd;">{quantity} signs</td>
    </tr>
    """)
    
    # Print sides
    sides = data.get('sides', '2')
    side_text = "Double-Sided" if sides == '2' else "Single-Sided" if sides == '1' else f"{sides} Sided"
    details.append(f"""
    <tr>
        <td style="padding: 8px; border: 1px solid #ddd;"><strong>Print Sides</strong></td>
        <td style="padding: 8px; border: 1px solid #ddd;">{side_text}</td>
    </tr>
    """)
    
    # Stakes information
    add_stakes = data.get('add_stakes')
    if add_stakes == 'Yes':
        stakes_qty = int(data.get('stakes_qty', quantity if quantity != 'Not specified' else 0))
        stakes_total = stakes_qty * 0.95
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Wire H-Stakes</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{stakes_qty} stakes @ $0.95 each = ${stakes_total:.2f}</td>
        </tr>
        """)
    else:
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Wire H-Stakes</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">Not included</td>
        </tr>
        """)
    
    # Grommets if specified
    grommets = data.get('grommets')
    if grommets and int(grommets) > 0:
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Grommets</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{grommets} grommets</td>
        </tr>
        """)
    
    # Customer information
    if data.get('customer_name'):
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Customer Name</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{data.get('customer_name')}</td>
        </tr>
        """)
    
    if data.get('customer_phone'):
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Phone</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{data.get('customer_phone')}</td>
        </tr>
        """)
    
    if data.get('customer_company'):
        details.append(f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>Company</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">{data.get('customer_company')}</td>
        </tr>
        """)
    
    details.append("</table>")
    
    # Add notes if any
    if data.get('notes'):
        details.append(f"<p><strong>Special Instructions:</strong> {data['notes']}</p>")
    
    return ''.join(details)

def _format_fallback_details(data):
    """Format fallback details for unknown calculator types"""
    details = ["<h4 style='color: #388e3c; margin: 10px 0;'>📋 Product Details</h4>"]
    
    # Render key product fields
    key_fields = ['material', 'size', 'quantity', 'qty', 'finish', 'width', 'height', 'dimensions']
    
    for field in key_fields:
        if field in data and data[field]:
            field_name = field.replace('_', ' ').title()
            details.append(f"<p><strong>{field_name}:</strong> {data[field]}</p>")
    
    # Add special requirements or notes
    if data.get('special_requirements'):
        details.append(f"<p><strong>Special Requirements:</strong> {data['special_requirements']}</p>")
    
    if data.get('notes'):
        details.append(f"<p><strong>Notes:</strong> {data['notes']}</p>")
    
    return ''.join(details)

def _format_uploaded_files(files_list):
    """Format uploaded files section"""
    if not isinstance(files_list, list) or not files_list:
        return ""
    
    details = [f"<p><strong>Uploaded Files:</strong> {len(files_list)} file(s)</p>"]
    
    for i, file_path in enumerate(files_list[:3], 1):  # Show first 3 files
        filename = file_path.split('/')[-1] if '/' in file_path else file_path
        # Extract original filename from UUID format: uuid_originalname.ext
        if '_' in filename:
            original_filename = '_'.join(filename.split('_')[1:])  # Remove UUID prefix
        else:
            original_filename = filename
        
        # Check if it's an image file and embed it
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        is_image = any(original_filename.lower().endswith(ext) for ext in image_extensions)
        
        if is_image and os_module.path.exists(file_path):
            try:
                import base64
                from PIL import Image
                import io
                
                # Open and resize large images to reduce email size
                with Image.open(file_path) as img:
                    # Convert to RGB if necessary (for PNG with transparency)
                    if img.mode in ('RGBA', 'LA', 'P'):
                        # Create white background
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        if img.mode == 'P':
                            img = img.convert('RGBA')
                        background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                        img = background
                    elif img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # Resize if too large (max 800x600 for email)
                    max_size = (800, 600)
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                    
                    # Save to bytes
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format='JPEG', quality=85, optimize=True)
                    img_data = base64.b64encode(img_bytes.getvalue()).decode()
                
                details.append(f"""
                <p>&nbsp;&nbsp;• <strong>{original_filename}</strong></p>
                <div style="margin: 10px 0; text-align: center;">
                    <img src="data:image/jpeg;base64,{img_data}" 
                         alt="{original_filename}" 
                         style="max-width: 400px; max-height: 300px; border: 1px solid #ddd; border-radius: 5px;">
                </div>
                """)
            except Exception as e:
                # Fallback if image can't be read
                details.append(f"<p>&nbsp;&nbsp;• {original_filename} <em>(image file uploaded - error processing)</em></p>")
        else:
            # For non-image files
            details.append(f"<p>&nbsp;&nbsp;• {original_filename} <em>(file uploaded)</em></p>")
            
    if len(files_list) > 3:
        details.append(f"<p>&nbsp;&nbsp;... and {len(files_list) - 3} more file(s)</p>")
    
    return ''.join(details)

def save_quote_to_file(quote_data, customer_info, quote_type):
    """Save quote details to a file as backup/fallback"""
    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"quotes/quote_{timestamp}_{quote_type.lower()}.txt"
        
        # Create quotes directory if it doesn't exist
        os_module.makedirs('quotes', exist_ok=True)
        
        with open(filename, 'w') as f:
            f.write(f"=== NEW {quote_type.upper()} QUOTE ===\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("CUSTOMER INFORMATION:\n")
            f.write(f"Name: {customer_info.get('name', 'Not provided')}\n")
            f.write(f"Email: {customer_info.get('email', 'Not provided')}\n")
            f.write(f"Phone: {customer_info.get('phone', 'Not provided')}\n")
            f.write(f"Company: {customer_info.get('company', 'Not provided')}\n\n")
            
            f.write("QUOTE DETAILS:\n")
            f.write(f"Total Price: ${quote_data.get('total', 0):.2f}\n")
            f.write(f"Category: {quote_data.get('category', 'Unknown')}\n")
            
            f.write("\nFULL QUOTE DATA:\n")
            for key, value in quote_data.items():
                f.write(f"{key}: {value}\n")
            
            f.write("\n" + "="*50 + "\n")
        
        logging.info(f"Quote saved to file: {filename}")
        return True
        
    except Exception as e:
        logging.error(f"Failed to save quote to file: {e}")
        return False

def test_email_configuration():
    """Test if email is properly configured"""
    required_vars = ['SENDER_EMAIL', 'SENDER_PASSWORD', 'NOTIFICATION_EMAIL']
    missing_vars = [var for var in required_vars if not os_module.environ.get(var)]
    
    if missing_vars:
        return False, f"Missing environment variables: {', '.join(missing_vars)}"
    
    return True, "Email configuration looks good"


def log_order_notification(order, success, error_msg=None):
    """
    Log order notification attempts to file for tracking
    """
    try:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_dir = 'order_notifications'
        os_module.makedirs(log_dir, exist_ok=True)
        
        filename = f"{log_dir}/notifications_{datetime.now().strftime('%Y_%m')}.txt"
        
        status_text = "SUCCESS" if success else f"FAILED - {error_msg}"
        
        with open(filename, 'a', encoding='utf-8') as f:
            f.write(f"\n{'='*50}\n")
            f.write(f"TIMESTAMP: {timestamp}\n")
            f.write(f"ORDER: {order.order_number}\n")
            f.write(f"CUSTOMER: {order.customer.name} ({order.customer.email})\n")
            f.write(f"STATUS: {order.status}\n")
            f.write(f"NOTIFICATION: {status_text}\n")
            f.write(f"{'='*50}\n")
            
    except Exception as e:
        logging.error(f"Error logging order notification: {e}")