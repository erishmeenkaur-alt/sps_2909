import { useState, useEffect } from "react";
import "@/App.css";
import axios from "axios";
import { Wheat, Plus, Trash2, Edit2, Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
  SheetFooter,
} from "@/components/ui/sheet";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { toast } from "sonner";
import * as XLSX from "xlsx";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CATEGORIES = [
  "Millets",
  "Flours",
  "Grains",
  "Pulses",
  "Spices",
  "Oils",
];

function App() {
  const [products, setProducts] = useState([]);
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [formData, setFormData] = useState({
    product_name: "",
    vendor: "",
    category: "",
    in_stock: 0,
    out_stock: 0,
  });

  // Fetch products
  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
    } catch (error) {
      console.error("Error fetching products:", error);
      toast.error("Failed to load products");
    }
  };

  useEffect(() => {
    fetchProducts();
  }, []);

  // Handle form input change
  const handleInputChange = (field, value) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  // Handle form submission
  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.product_name || !formData.vendor || !formData.category) {
      toast.error("Please fill all required fields");
      return;
    }

    try {
      if (editingProduct) {
        // Update existing product
        await axios.put(`${API}/products/${editingProduct.id}`, formData);
        toast.success("Product updated successfully");
      } else {
        // Create new product
        await axios.post(`${API}/products`, formData);
        toast.success("Product added successfully");
      }

      // Reset form and close sheet
      setFormData({
        product_name: "",
        vendor: "",
        category: "",
        in_stock: 0,
        out_stock: 0,
      });
      setEditingProduct(null);
      setIsSheetOpen(false);
      fetchProducts();
    } catch (error) {
      console.error("Error saving product:", error);
      toast.error("Failed to save product");
    }
  };

  // Handle edit product
  const handleEdit = (product) => {
    setEditingProduct(product);
    setFormData({
      product_name: product.product_name,
      vendor: product.vendor,
      category: product.category,
      in_stock: product.in_stock,
      out_stock: product.out_stock,
    });
    setIsSheetOpen(true);
  };

  // Handle delete product
  const handleDelete = async (id) => {
    if (!window.confirm("Are you sure you want to delete this product?")) {
      return;
    }

    try {
      await axios.delete(`${API}/products/${id}`);
      toast.success("Product deleted successfully");
      fetchProducts();
    } catch (error) {
      console.error("Error deleting product:", error);
      toast.error("Failed to delete product");
    }
  };

  // Handle sheet close
  const handleSheetClose = () => {
    setIsSheetOpen(false);
    setEditingProduct(null);
    setFormData({
      product_name: "",
      vendor: "",
      category: "",
      in_stock: 0,
      out_stock: 0,
    });
  };

  // Download Excel
  const handleDownload = () => {
    if (products.length === 0) {
      toast.error("No products to download");
      return;
    }

    try {
      const currentDate = new Date();
      const dateStr = currentDate.toISOString().split('T')[0];

      // Prepare data for Excel
      const excelData = products.map((product) => ({
        "Product Name": product.product_name,
        "Category": product.category,
        "Vendor": product.vendor,
        "In Stock": product.in_stock,
        "Out Stock": product.out_stock,
        "Current Stock": product.in_stock - product.out_stock,
        "Date": dateStr,
      }));

      // Create workbook and worksheet
      const ws = XLSX.utils.json_to_sheet(excelData);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Inventory");

      // Download file
      XLSX.writeFile(wb, `stock_${dateStr}.xlsx`);
      toast.success("Excel file downloaded successfully");
    } catch (error) {
      console.error("Error downloading Excel:", error);
      toast.error("Failed to download Excel file");
    }
  };

  // Calculate current date
  const currentDate = new Date().toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });

  return (
    <div className="dashboard-container min-h-screen bg-stone-50">
      <div className="max-w-7xl mx-auto p-6 md:p-8 lg:p-12 relative z-10">
        {/* Header Section */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-12 h-12 bg-lime-700 rounded-xl flex items-center justify-center shadow-md shadow-lime-900/10">
              <Wheat className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-4xl font-outfit font-semibold tracking-tight text-stone-900">
                Inventory Management
              </h1>
              <p className="text-sm font-public-sans text-stone-500 mt-1">
                {currentDate}
              </p>
            </div>
          </div>
        </div>

        {/* Action Bar */}
        <div className="flex justify-between items-center mb-6 gap-4 flex-wrap">
          <div className="flex gap-3">
            <Sheet open={isSheetOpen} onOpenChange={setIsSheetOpen}>
              <SheetTrigger asChild>
                <Button
                  data-testid="add-product-btn"
                  onClick={() => handleSheetClose()}
                  className="bg-lime-700 text-white hover:bg-lime-800 shadow-md shadow-lime-900/10 h-10 px-4 py-2 rounded-md font-medium active:scale-95"
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Add Product
                </Button>
              </SheetTrigger>
              <SheetContent className="fixed z-50 gap-4 bg-white p-6 shadow-lg inset-y-0 right-0 h-full w-3/4 border-l border-stone-200 sm:max-w-sm overflow-y-auto">
                <SheetHeader>
                  <SheetTitle className="text-2xl font-outfit font-semibold text-stone-900">
                    {editingProduct ? "Edit Product" : "Add New Product"}
                  </SheetTitle>
                  <SheetDescription className="text-sm text-stone-500">
                    {editingProduct
                      ? "Update product information"
                      : "Enter product details to add to inventory"}
                  </SheetDescription>
                </SheetHeader>

                <form onSubmit={handleSubmit} className="space-y-6 mt-6">
                  <div className="space-y-2">
                    <Label
                      htmlFor="product_name"
                      className="text-sm font-medium text-stone-700"
                    >
                      Product Name *
                    </Label>
                    <Input
                      data-testid="product-name-input"
                      id="product_name"
                      value={formData.product_name}
                      onChange={(e) =>
                        handleInputChange("product_name", e.target.value)
                      }
                      placeholder="Enter product name"
                      className="flex h-10 w-full rounded-md border border-stone-200 bg-stone-50 px-3 py-2 text-sm placeholder:text-stone-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime-600 focus-visible:ring-offset-2"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label
                      htmlFor="vendor"
                      className="text-sm font-medium text-stone-700"
                    >
                      Vendor *
                    </Label>
                    <Input
                      data-testid="vendor-input"
                      id="vendor"
                      value={formData.vendor}
                      onChange={(e) =>
                        handleInputChange("vendor", e.target.value)
                      }
                      placeholder="Enter vendor name"
                      className="flex h-10 w-full rounded-md border border-stone-200 bg-stone-50 px-3 py-2 text-sm placeholder:text-stone-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime-600 focus-visible:ring-offset-2"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label
                      htmlFor="category"
                      className="text-sm font-medium text-stone-700"
                    >
                      Category *
                    </Label>
                    <Select
                      value={formData.category}
                      onValueChange={(value) =>
                        handleInputChange("category", value)
                      }
                      required
                    >
                      <SelectTrigger
                        data-testid="category-select"
                        className="flex h-10 w-full rounded-md border border-stone-200 bg-stone-50 px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime-600 focus-visible:ring-offset-2"
                      >
                        <SelectValue placeholder="Select category" />
                      </SelectTrigger>
                      <SelectContent className="bg-white border border-stone-200 rounded-md shadow-lg">
                        {CATEGORIES.map((cat) => (
                          <SelectItem
                            key={cat}
                            value={cat}
                            className="cursor-pointer hover:bg-stone-100 px-3 py-2"
                          >
                            {cat}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="space-y-2">
                    <Label
                      htmlFor="in_stock"
                      className="text-sm font-medium text-stone-700"
                    >
                      In Stock *
                    </Label>
                    <Input
                      data-testid="in-stock-input"
                      id="in_stock"
                      type="number"
                      min="0"
                      value={formData.in_stock}
                      onChange={(e) =>
                        handleInputChange("in_stock", parseInt(e.target.value) || 0)
                      }
                      placeholder="Enter quantity"
                      className="flex h-10 w-full rounded-md border border-stone-200 bg-stone-50 px-3 py-2 text-sm placeholder:text-stone-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime-600 focus-visible:ring-offset-2"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label
                      htmlFor="out_stock"
                      className="text-sm font-medium text-stone-700"
                    >
                      Out Stock
                    </Label>
                    <Input
                      data-testid="out-stock-input"
                      id="out_stock"
                      type="number"
                      min="0"
                      value={formData.out_stock}
                      onChange={(e) =>
                        handleInputChange("out_stock", parseInt(e.target.value) || 0)
                      }
                      placeholder="Enter quantity"
                      className="flex h-10 w-full rounded-md border border-stone-200 bg-stone-50 px-3 py-2 text-sm placeholder:text-stone-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime-600 focus-visible:ring-offset-2"
                    />
                  </div>

                  <SheetFooter className="flex gap-3 mt-8">
                    <Button
                      type="button"
                      onClick={handleSheetClose}
                      variant="outline"
                      className="border border-stone-300 bg-transparent hover:bg-stone-100 text-stone-700 h-10 px-4 py-2 rounded-md font-medium"
                    >
                      Cancel
                    </Button>
                    <Button
                      data-testid="submit-product-btn"
                      type="submit"
                      className="bg-lime-700 text-white hover:bg-lime-800 shadow-md shadow-lime-900/10 h-10 px-4 py-2 rounded-md font-medium"
                    >
                      {editingProduct ? "Update" : "Add"} Product
                    </Button>
                  </SheetFooter>
                </form>
              </SheetContent>
            </Sheet>
          </div>

          <Button
            data-testid="download-excel-btn"
            onClick={handleDownload}
            variant="outline"
            className="border border-stone-300 bg-white hover:bg-stone-50 text-stone-700 h-10 px-4 py-2 rounded-md font-medium shadow-sm"
          >
            <Download className="w-4 h-4 mr-2" />
            Download Excel
          </Button>
        </div>

        {/* Products Table */}
        <div className="bg-white rounded-xl border border-stone-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow className="border-b border-stone-200 bg-stone-50/50 hover:bg-stone-50/50">
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500">
                    Product Name
                  </TableHead>
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500">
                    Category
                  </TableHead>
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500">
                    Vendor
                  </TableHead>
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500 text-right">
                    In Stock
                  </TableHead>
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500 text-right">
                    Out Stock
                  </TableHead>
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500 text-right">
                    Current Stock
                  </TableHead>
                  <TableHead className="p-4 font-public-sans text-xs font-bold uppercase tracking-wider text-stone-500 text-center">
                    Actions
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {products.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={7}
                      className="text-center py-12 text-stone-500"
                    >
                      No products found. Add your first product to get started.
                    </TableCell>
                  </TableRow>
                ) : (
                  products.map((product) => (
                    <TableRow
                      key={product.id}
                      data-testid={`product-row-${product.id}`}
                      className="border-b border-stone-100 hover:bg-stone-50/50"
                    >
                      <TableCell className="p-4 font-public-sans text-sm text-stone-900 font-medium">
                        {product.product_name}
                      </TableCell>
                      <TableCell className="p-4">
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800 border border-amber-200">
                          {product.category}
                        </span>
                      </TableCell>
                      <TableCell className="p-4 font-public-sans text-sm text-stone-700">
                        {product.vendor}
                      </TableCell>
                      <TableCell className="p-4 font-public-sans text-sm text-stone-900 font-medium text-right">
                        {product.in_stock}
                      </TableCell>
                      <TableCell className="p-4 font-public-sans text-sm text-stone-900 font-medium text-right">
                        {product.out_stock}
                      </TableCell>
                      <TableCell className="p-4 font-public-sans text-sm text-stone-900 font-semibold text-right">
                        <span
                          className={`inline-flex items-center px-2.5 py-1 rounded-md text-sm font-semibold ${
                            product.in_stock - product.out_stock > 0
                              ? "bg-lime-100 text-lime-800"
                              : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {product.in_stock - product.out_stock}
                        </span>
                      </TableCell>
                      <TableCell className="p-4">
                        <div className="flex items-center justify-center gap-2">
                          <Button
                            data-testid={`edit-product-${product.id}`}
                            onClick={() => handleEdit(product)}
                            variant="ghost"
                            size="sm"
                            className="h-8 w-8 p-0 hover:bg-stone-100 text-stone-600 rounded-md"
                          >
                            <Edit2 className="w-4 h-4" />
                          </Button>
                          <Button
                            data-testid={`delete-product-${product.id}`}
                            onClick={() => handleDelete(product.id)}
                            variant="ghost"
                            size="sm"
                            className="h-8 w-8 p-0 hover:bg-rose-100 text-rose-600 rounded-md"
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;