# Sudheer Pendem - Portfolio Website

A professional, single-page portfolio website for a Cyber Security Analyst & Software Engineer.

![Portfolio Preview](https://img.shields.io/badge/Status-Live-brightgreen)
![License](https://img.shields.io/badge/License-MIT-blue)

## 🚀 Features

- **Modern Design**: Clean, professional UI with glassmorphism effects
- **Dark/Light Mode**: Theme toggle with localStorage persistence
- **Fully Responsive**: Mobile-first design that works on all devices
- **Smooth Animations**: Scroll-reveal animations and hover effects
- **Contact Form**: Serverless backend with email/webhook notifications
- **SEO Optimized**: Meta tags and semantic HTML structure

## 🛠️ Tech Stack

- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript
- **Icons**: Lucide Icons
- **Backend**: Vercel Serverless Functions (Node.js)
- **Hosting**: Vercel

## 📦 Project Structure

```
sudheer-portfolio/
├── index.html          # Main portfolio page
├── api/
│   ├── contact.js      # Contact form handler
│   └── health.js       # Health check endpoint
├── assets/             # Images and static files
├── package.json        # Project configuration
├── vercel.json         # Vercel deployment config
├── .env.example        # Environment variables template
└── README.md           # This file
```

## 🚀 Deployment to Vercel

### Option 1: Deploy via Vercel Dashboard (Easiest)

1. Push this code to a GitHub repository
2. Go to [vercel.com](https://vercel.com) and sign in
3. Click "New Project"
4. Import your GitHub repository
5. Click "Deploy"

### Option 2: Deploy via Vercel CLI

1. Install Vercel CLI:
   ```bash
   npm install -g vercel
   ```

2. Login to Vercel:
   ```bash
   vercel login
   ```

3. Deploy:
   ```bash
   vercel
   ```

4. For production deployment:
   ```bash
   vercel --prod
   ```

## ⚙️ Environment Variables

Set these in your Vercel project settings (Settings → Environment Variables):

| Variable | Description | Required |
|----------|-------------|----------|
| `RESEND_API_KEY` | Resend API key for emails | Optional |
| `DISCORD_WEBHOOK_URL` | Discord webhook for notifications | Optional |
| `SLACK_WEBHOOK_URL` | Slack webhook for notifications | Optional |

## 📧 Setting Up Contact Form Notifications

### Option 1: Discord Webhook (Recommended - Free)

1. Open Discord and go to your server
2. Edit a channel → Integrations → Webhooks
3. Create a new webhook and copy the URL
4. Add `DISCORD_WEBHOOK_URL` to Vercel environment variables

### Option 2: Email via Resend

1. Sign up at [resend.com](https://resend.com)
2. Get your API key
3. Add `RESEND_API_KEY` to Vercel environment variables
4. Uncomment the Resend code in `api/contact.js`

### Option 3: Email via SendGrid

1. Sign up at [sendgrid.com](https://sendgrid.com)
2. Get your API key
3. Add `SENDGRID_API_KEY` to Vercel environment variables
4. Uncomment the SendGrid code in `api/contact.js`

## 🧪 Local Development

1. Install dependencies:
   ```bash
   npm install
   ```

2. Run development server:
   ```bash
   npm run dev
   ```
   
   Or use Vercel CLI:
   ```bash
   vercel dev
   ```

3. Open [http://localhost:3000](http://localhost:3000)

## 📝 Customization

### Updating Content

Edit `index.html` to update:
- Personal information
- Skills and technologies
- Work experience
- Projects
- Contact details
- Social links

### Updating Colors

The color palette is defined in the Tailwind config within `index.html`:
- `primary`: Indigo shades
- `secondary`: Emerald shades

### Adding a Resume

1. Add your resume PDF to the `assets/` folder
2. Update the "Download Resume" button href in `index.html`

## 📄 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/contact` | POST | Handle contact form submissions |
| `/api/health` | GET | Health check for monitoring |

## 🔒 Security Features

- XSS Protection headers
- Content-Type-Options: nosniff
- Frame-Options: DENY
- Input validation and sanitization
- CORS configuration

## 📈 Performance

- No build step required (static HTML)
- CDN-delivered assets (Tailwind, Lucide)
- Optimized for Core Web Vitals
- Lazy-loaded animations

## 📜 License

MIT License - feel free to use this template for your own portfolio!

## 👤 Author

**Sudheer Pendem**
- Email: sudheerpaani2426@gmail.com
- Location: Hyderabad, India

---

Built with ❤️ by Sudheer
