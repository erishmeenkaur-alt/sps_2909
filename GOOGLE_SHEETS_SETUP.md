# Google Sheets Backup Setup Guide

## Step 1: Create a Google Cloud Project

1. Go to **Google Cloud Console**: https://console.cloud.google.com
2. Create a new project:
   - Click **Select Project → New Project**
   - Name it: `inventory-management-backup`
   - Click **Create**

## Step 2: Enable Google Sheets API

1. Go to **APIs & Services → Library**
2. Search for **Google Sheets API**
3. Click **Enable**

## Step 3: Configure OAuth Consent Screen

1. Go to **APIs & Services → OAuth consent screen**
2. Choose **External → Create**
3. Fill in the required fields:
   - App name: `Inventory Management Backup`
   - User support email: your email
   - Developer contact email: your email
4. Click **Save and Continue**
5. Under **Scopes → Add or Remove Scopes**:
   - Add: `https://www.googleapis.com/auth/spreadsheets`
   - Add: `https://www.googleapis.com/auth/spreadsheets.readonly`
6. Under **Test users** → Add your Google email
7. Click **Save and Continue → Back to Dashboard**

## Step 4: Create OAuth Credentials

1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → OAuth client ID**
3. Choose **Web application**
4. Name it: `inventory-management`
5. Add Authorized redirect URIs:
   ```
   https://inventory-pro-143.preview.emergentagent.com/api/oauth/sheets/callback
   ```
6. Click **Create**
7. **IMPORTANT**: Copy the **Client ID** and **Client Secret**

## Step 5: Add Credentials to Application

1. Open `/app/backend/.env` file
2. Add the following lines with your credentials:
   ```
   GOOGLE_CLIENT_ID="your-client-id-here"
   GOOGLE_CLIENT_SECRET="your-client-secret-here"
   ```
3. Save the file
4. Restart the backend:
   ```bash
   sudo supervisorctl restart backend
   ```

## Step 6: Connect Google Sheets in the App

1. Login to your inventory management app as admin
2. Go to Settings or Backup section
3. Click "Connect Google Sheets"
4. Authorize the application
5. Configure backup settings:
   - Enable/disable auto backup
   - Set backup interval (default: 12 hours)

## Usage

### Manual Backup
- Click "Backup Now" button in the dashboard
- Data will be exported to Google Sheets instantly

### Auto Backup
- Enable auto backup in settings
- Set interval (hours between backups)
- System will automatically backup at configured intervals

### View Backups
- Backups are stored in your Google Drive
- File name: "Inventory Backup"
- Each backup updates the spreadsheet with latest data

## Troubleshooting

**Error: "Google OAuth not configured"**
- Make sure you've added GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env file
- Restart the backend after adding credentials

**Error: "Invalid redirect URI"**
- Ensure the redirect URI in Google Cloud Console exactly matches your app URL
- Format: `https://inventory-pro-143.preview.emergentagent.com/api/oauth/sheets/callback`

**Error: "Access denied"**
- Make sure you've added your email to Test users in OAuth consent screen
- Try disconnecting and reconnecting Google Sheets

## Data Backup Format

The backup includes:
- Product Name
- Category
- Latest Vendor
- In Stock (kg)
- Out Stock (kg)
- Current Stock (kg)
- Threshold (10% of current stock in kg)
- Backup Date & Time
