
import { useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from "react-router-dom";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Ingredients from "./pages/Ingredients";
import ShoppingList from "./pages/ShoppingList";
import Profile from "./pages/Profile";
import Dashboard from "./pages/Dashboard";
import Recipes from "./pages/Recipes";
import Nutrition from "./pages/Nutrition";

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(
    Boolean(localStorage.getItem("access"))
  );

  const handleLogin = () => {
    setIsLoggedIn(true);
  };

  return (
    <BrowserRouter>
      <Routes>

        {/* HOME */}
        <Route
          path="/"
          element={
            <Navigate
              to={isLoggedIn ? "/ingredients" : "/login"}
              replace
            />
          }
        />

        {/* LOGIN */}
        <Route
          path="/login"
          element={
            isLoggedIn
              ? <Navigate to="/ingredients" replace />
              : <Login onLogin={handleLogin} />
          }
        />

        {/* REGISTER */}
        <Route
          path="/register"
          element={
            isLoggedIn
              ? <Navigate to="/ingredients" replace />
              : <Register />
          }
        />

        {/* DASHBOARD */}
        <Route
          path="/dashboard"
          element={
            isLoggedIn
              ? <Dashboard />
              : <Navigate to="/login" replace />
          }
        />

        {/* INGREDIENTS */}
        <Route
          path="/ingredients"
          element={
            isLoggedIn
              ? <Ingredients />
              : <Navigate to="/login" replace />
          }
        />

        {/* RECIPES */}
        <Route
          path="/recipes"
          element={
            isLoggedIn
              ? <Recipes />
              : <Navigate to="/login" replace />
          }
        />

        {/* NUTRITION */}
        <Route
          path="/nutrition"
          element={
            isLoggedIn
              ? <Nutrition />
              : <Navigate to="/login" replace />
          }
        />

        {/* SHOPPING LIST */}
        <Route
          path="/shopping-list"
          element={
            isLoggedIn
              ? <ShoppingList />
              : <Navigate to="/login" replace />
          }
        />

        {/* PROFILE */}
        <Route
          path="/profile"
          element={
            isLoggedIn
              ? <Profile />
              : <Navigate to="/login" replace />
          }
        />

        {/* UNKNOWN ROUTES */}
        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

      </Routes>
    </BrowserRouter>
  );
}

export default App;








