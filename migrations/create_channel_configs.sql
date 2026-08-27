CREATE TABLE IF NOT EXISTS public.channel_configs (
    channel    varchar(50) PRIMARY KEY,
    enabled    bool DEFAULT true NOT NULL,
    capabilities jsonb NOT NULL DEFAULT '[]'::jsonb,
    updated_at timestamptz DEFAULT now() NOT NULL
);

INSERT INTO public.channel_configs (channel, enabled, capabilities)
VALUES
    ('whatsapp', true, '[
        {"key":"text","label":"Text Message","description":"Send plain text messages to recipients.","enabled":true},
        {"key":"image","label":"Image / Document","description":"Send images, PDFs, and other document types.","enabled":true},
        {"key":"attachment","label":"Attachment","description":"Allow file attachments to be sent alongside messages.","enabled":true},
        {"key":"template","label":"Template Message","description":"Use pre-approved templates for outbound delivery.","enabled":true}
    ]'::jsonb),
    ('sms', true, '[
        {"key":"text","label":"Text Message","description":"Send plain text messages to recipients.","enabled":true},
        {"key":"image","label":"Image / Document","description":"Send images, PDFs, and other document types.","enabled":false},
        {"key":"attachment","label":"Attachment","description":"Allow file attachments to be sent alongside messages.","enabled":false},
        {"key":"template","label":"Template Message","description":"Use pre-approved templates for outbound delivery.","enabled":true}
    ]'::jsonb),
    ('email', true, '[
        {"key":"text","label":"Text Message","description":"Send plain text messages to recipients.","enabled":true},
        {"key":"image","label":"Image / Document","description":"Send images, PDFs, and other document types.","enabled":true},
        {"key":"attachment","label":"Attachment","description":"Allow file attachments to be sent alongside messages.","enabled":true},
        {"key":"template","label":"Template Message","description":"Use pre-approved templates for outbound delivery.","enabled":true}
    ]'::jsonb)
ON CONFLICT (channel) DO NOTHING;
