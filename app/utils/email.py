import os
import resend


class EmailService:
    def __init__(self):
        resend.api_key = os.getenv("RESEND_API_KEY")

    def send_reset_password_email(self, email: str, name: str, token: str):
        link = f"{os.getenv('FRONTEND_URL')}/reset-password?token={token}"

        return resend.Emails.send({
            "from": "Property Listing Platform <onboarding@resend.dev>",
            "to": email,
            "subject": "Reset your password",
            "html": f"""
                <!DOCTYPE html>
                <html>
                <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
                    <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff;
                                border-radius: 8px; padding: 40px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                        <h2 style="color: #333333;">Password Reset Request</h2>
                        <p style="color: #555555;">Hi {name},</p>
                        <p style="color: #555555;">
                            We received a request to reset your password. Click the button below
                            to choose a new password. This link will expire in <strong>30 minutes</strong>.
                        </p>
                        <div style="text-align: center; margin: 30px 0;">
                            <a href="{link}"
                               style="background-color: #4F46E5; color: #ffffff; padding: 14px 28px;
                                      text-decoration: none; border-radius: 6px; font-size: 16px;
                                      display: inline-block;">
                                Reset Password
                            </a>
                        </div>
                        <p style="color: #888888; font-size: 13px;">
                            If you did not request a password reset, you can safely ignore this email.
                            Your password will remain unchanged.
                        </p>
                        <hr style="border: none; border-top: 1px solid #eeeeee; margin: 20px 0;" />
                        <p style="color: #aaaaaa; font-size: 12px; text-align: center;">
                            &copy; Property Listing Platform. All rights reserved.
                        </p>
                    </div>
                </body>
                </html>
            """,
        })
