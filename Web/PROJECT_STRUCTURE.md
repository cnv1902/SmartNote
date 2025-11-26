# React Project Architecture - NotePlus

## 📁 Cấu Trúc Folder (Best Practice)

```
src/
├── layouts/                    # Layout components dùng chung
│   ├── MainLayout.tsx          # Layout cho dashboard (có Navbar, Sidebar, Footer)
│   └── AuthLayout.tsx          # Layout cho authentication pages (simple)
│
├── pages/                      # Page components (route-level)
│   ├── Dashboard.tsx           # Trang chính - danh sách ghi chú
│   ├── SignIn.tsx              # Trang đăng nhập
│   └── SignUp.tsx              # Trang đăng ký
│
├── components/                 # Reusable components
│   ├── Navbar.tsx              # Top navigation bar
│   ├── Sidebar.tsx             # Left sidebar navigation
│   ├── Footer.tsx              # Footer component
│   ├── Loader.tsx              # Loading indicator
│   ├── NoteCard.tsx            # Card hiển thị ghi chú
│   └── TagSidebar.tsx          # Right sidebar (tag list)
│
├── types/                      # TypeScript type definitions
│   └── index.ts                # Note, Task, Tag interfaces
│
├── App.tsx                     # Root component với routing logic
└── main.tsx                    # Entry point
```

---

## 🏗️ Architecture Pattern

### **1. Layout Components**
Layout components wrap page content và cung cấp cấu trúc chung.

#### **MainLayout.tsx**
- Dùng cho: Dashboard, Settings, Profile...
- Bao gồm: `<Navbar />`, `<Sidebar />`, `<Footer />`
- Nhận `children` prop để render page content

#### **AuthLayout.tsx**
- Dùng cho: SignIn, SignUp, ForgotPassword...
- Chỉ có: Logo + Card wrapper
- Không có Navbar/Sidebar

---

### **2. Page Components**
- **Dashboard.tsx**: Content chính (notes grid, filtering, view modes)
- **SignIn.tsx**: Form đăng nhập
- **SignUp.tsx**: Form đăng ký

Mỗi page được wrap bởi layout tương ứng:
```tsx
// Dashboard sử dụng MainLayout
<MainLayout>
  <TagSidebar />
  {/* Dashboard content */}
</MainLayout>

// SignIn sử dụng AuthLayout
<AuthLayout loading={loading}>
  {/* SignIn form */}
</AuthLayout>
```

---

### **3. Reusable Components**
- **Navbar**: Search, notifications, user dropdown
- **Sidebar**: Navigation menu, user profile, add new button
- **NoteCard**: Hiển thị ghi chú với nhiều types (text, tasks, images)
- **TagSidebar**: Right sidebar quản lý tags
- **Footer**: Copyright, links
- **Loader**: Loading spinner

---

## 🔄 Routing Strategy

### Current: Simple Path-Based Routing
```tsx
// App.tsx
const currentPath = window.location.pathname;

switch (currentPath) {
  case '/sign-in':
    return <SignIn />;
  case '/sign-up':
    return <SignUp />;
  case '/':
  default:
    return <Dashboard />;
}
```

### Recommended: React Router (Upgrade)
```bash
npm install react-router-dom
```

```tsx
// App.tsx với React Router
import { BrowserRouter, Routes, Route } from 'react-router-dom';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/sign-in" element={<SignIn />} />
        <Route path="/sign-up" element={<SignUp />} />
        <Route path="/" element={<Dashboard />} />
      </Routes>
    </BrowserRouter>
  );
}
```

---

## 📝 Component Rules

### ✅ Đã Tuân Thủ
1. **className** thay vì `class`
2. **onClick, onChange** thay vì `onclick, onchange`
3. **htmlFor** thay vì `for`
4. **{/* comment */}** thay vì `<!-- comment -->`
5. Functional components với hooks
6. TypeScript với strict typing
7. Mỗi component < 300 dòng
8. Controlled inputs với state management
9. Không sử dụng jQuery
10. Asset paths: `/assets/...`

---

## 🎯 Component Breakdown

### **Dashboard Page** (250 dòng)
```
Dashboard.tsx
  ├─ MainLayout (wrapper)
  │   ├─ Navbar
  │   ├─ Sidebar
  │   └─ Footer
  ├─ TagSidebar (right sidebar)
  ├─ Desktop Header (mail/notification icons)
  └─ Notes Section
      ├─ Tab filtering (All, Shared, Pinned, Favorite)
      ├─ View toggle (Grid/List)
      └─ NoteCard[] (map filtered notes)
```

### **Auth Pages** (~80 dòng each)
```
SignIn.tsx / SignUp.tsx
  └─ AuthLayout (wrapper)
      ├─ Logo
      └─ Form
          ├─ Inputs (controlled)
          ├─ Validation
          └─ Submit button
```

---

## 🚀 Next Steps (Optional Enhancements)

### 1. **Install React Router**
```bash
npm install react-router-dom
```

### 2. **Add State Management**
- Context API cho user auth state
- Redux Toolkit cho complex state

### 3. **Form Validation**
```bash
npm install react-hook-form zod
```

### 4. **API Integration**
- Axios/Fetch để kết nối backend
- Environment variables (.env)

### 5. **Convert Modals**
- Tạo Modal components thay vì Bootstrap modals
- Use React Portal

### 6. **Testing**
```bash
npm install vitest @testing-library/react
```

---

## 📦 Dependencies

### Current
- React 18.x
- TypeScript 5.x
- Vite (build tool)
- Bootstrap CSS (retained from HTML)

### Recommended Additions
- `react-router-dom` - Client-side routing
- `react-hook-form` - Form validation
- `axios` - API calls
- `@tanstack/react-query` - Data fetching

---

## 🎨 Styling

### Current Approach
- Bootstrap classes từ HTML gốc
- Icon libraries: Font Awesome, Line Awesome, Remix Icon
- Custom CSS: `/assets/css/backend.css`

### Best Practice
```tsx
// Component-scoped CSS modules (tương lai)
import styles from './Dashboard.module.css';

<div className={styles.container}>
```

---

## 🔑 Key Features

### ✅ Implemented
- Layout separation (Auth vs Main)
- Reusable component architecture
- TypeScript type safety
- Controlled form inputs
- Tab filtering system
- Grid/List view toggle
- Tag management sidebar

### 📋 TODO
- [ ] React Router integration
- [ ] Authentication context
- [ ] API integration
- [ ] Form validation with react-hook-form
- [ ] Convert Bootstrap modals to React components
- [ ] Add unit tests
- [ ] Error boundaries
- [ ] Loading states optimization

---

## 💡 Tips

### When to Create New Components
- Code > 300 dòng → Tách component
- Logic lặp lại → Extract component
- State phức tạp → Consider custom hook

### Layout Selection
- **MainLayout**: Trang cần navigation (Dashboard, Settings, Profile)
- **AuthLayout**: Trang authentication (Login, Register, Reset Password)
- **No Layout**: Modals, Popups, Error pages

### State Management
- **Local State** (useState): Form inputs, UI toggles
- **Context**: User auth, theme, language
- **External Library**: Complex app state (Redux, Zustand)

---

Đã chuyển đổi thành công 3 HTML files → React architecture với Layout pattern! 🎉
