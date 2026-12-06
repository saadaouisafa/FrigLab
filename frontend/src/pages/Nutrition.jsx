import Navbar from "../components/Navbar";
import NutritionPanel from "../components/NutritionPanel";
import Sidebar from "../components/Sidebar";

const Nutrition = () => {
  return (
    <div className="refrigerator-layout">
      <Sidebar />

      <div className="main-wrapper">
        <Navbar />

        <main className="main-content nutrition-page">
          <NutritionPanel variant="page" />
        </main>
      </div>
    </div>
  );
};

export default Nutrition;
