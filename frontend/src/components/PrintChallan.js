import React, { useState, useEffect } from 'react';
import { Building2, Phone, Mail, Globe, FileText, Truck, MapPin } from 'lucide-react';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Button } from './ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;

export const PrintChallan = ({ transactions = [], products = [], warehouse, onClose }) => {
  const [warehouses, setWarehouses] = useState([]);
  const [selectedFromWarehouse, setSelectedFromWarehouse] = useState(null);
  const [toDetails, setToDetails] = useState({
    name: '',
    address: '',
    phone: '',
    gst: ''
  });
  const [transportDetails, setTransportDetails] = useState({
    vehicleNo: '',
    driverName: '',
    driverPhone: ''
  });
  const [loading, setLoading] = useState(true);

  // Fetch warehouses on mount
  useEffect(() => {
    const fetchWarehouses = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API}/api/admin/warehouses/list`, { withCredentials: true });
        console.log("Warehouses fetched:", response.data);
        if (response.data && response.data.length > 0) {
          setWarehouses(response.data);
          // Auto-select current warehouse
          const currentWh = response.data.find(w => w.warehouse_name === warehouse);
          if (currentWh) {
            setSelectedFromWarehouse(currentWh);
          } else {
            setSelectedFromWarehouse(response.data[0]);
          }
        }
      } catch (error) {
        console.error("Error fetching warehouses:", error);
        // Fallback to default warehouse
        const defaultWh = {
          id: 'default',
          warehouse_name: warehouse || 'Main Warehouse',
          location: 'Amritsar, Punjab',
          address: `${warehouse || 'Main Warehouse'}, Amritsar, Punjab`
        };
        setWarehouses([defaultWh]);
        setSelectedFromWarehouse(defaultWh);
      } finally {
        setLoading(false);
      }
    };
    fetchWarehouses();
  }, [warehouse]);

  const handlePrint = () => {
    window.print();
  };

  const currentDate = new Date().toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'long',
    year: 'numeric'
  });

  const challanNo = `CH-${Date.now().toString().slice(-8)}`;
  
  // Calculate total quantity
  const totalQuantity = transactions.reduce((sum, t) => sum + (t.quantity || 0), 0);

  // Get product details for each transaction
  const getProductForTransaction = (trans) => {
    return products.find(p => p.id === trans.product_id) || {};
  };

  return (
    <div className="print-challan-container">
      <style>{`
        @media print {
          body * {
            visibility: hidden;
          }
          .print-challan-container, .print-challan-container * {
            visibility: visible;
          }
          .print-challan-container {
            position: absolute;
            left: 0;
            top: 0;
            width: 100%;
            padding: 0;
            margin: 0;
          }
          .no-print {
            display: none !important;
          }
          .challan-content {
            padding: 15px;
          }
          @page {
            size: A4;
            margin: 8mm;
          }
          /* Ensure table doesn't break mid-row */
          table {
            page-break-inside: auto;
          }
          tr {
            page-break-inside: avoid;
            page-break-after: auto;
          }
          thead {
            display: table-header-group;
          }
          tfoot {
            display: table-footer-group;
          }
          /* Header repeating on each page */
          .challan-header {
            position: running(header);
          }
          /* Force page break before signature section if needed */
          .signature-section {
            page-break-inside: avoid;
          }
        }
        @media screen {
          .challan-content {
            max-width: 800px;
            margin: 0 auto;
          }
        }
      `}</style>

      {/* Input Form - Only shown on screen */}
      <div className="no-print mb-6 space-y-4">
        {/* FROM Warehouse Selection */}
        <div className="p-4 bg-lime-50 border border-lime-200 rounded-lg">
          <h4 className="font-bold text-lime-800 mb-4 flex items-center gap-2">
            <Building2 className="w-5 h-5" />
            FROM (Dispatch Warehouse)
          </h4>
          <div className="space-y-2">
            <Label>Select Warehouse *</Label>
            {loading ? (
              <div className="p-2 border rounded bg-stone-50 text-stone-500">Loading warehouses...</div>
            ) : warehouses.length === 0 ? (
              <div className="p-2 border rounded bg-amber-50 text-amber-700">No warehouses found</div>
            ) : (
              <Select 
                value={selectedFromWarehouse?.id || ''} 
                onValueChange={(value) => {
                  const wh = warehouses.find(w => w.id === value);
                  setSelectedFromWarehouse(wh);
                }}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select dispatch warehouse">
                    {selectedFromWarehouse ? `${selectedFromWarehouse.warehouse_name} - ${selectedFromWarehouse.location}` : "Select dispatch warehouse"}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {warehouses.map((wh) => (
                    <SelectItem key={wh.id} value={wh.id}>
                      {wh.warehouse_name} - {wh.location}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
            {selectedFromWarehouse && (
              <p className="text-sm text-lime-700 mt-2">
                <MapPin className="w-3 h-3 inline mr-1" />
                {selectedFromWarehouse.location}
              </p>
            )}
          </div>
        </div>

        {/* TO Details - Manual Entry */}
        <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg">
          <h4 className="font-bold text-amber-800 mb-4 flex items-center gap-2">
            <Truck className="w-5 h-5" />
            TO (Receiver Details) - Fill Manually
          </h4>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>Party/Company Name</Label>
              <Input
                value={toDetails.name}
                onChange={(e) => setToDetails({...toDetails, name: e.target.value})}
                placeholder="Enter receiver name"
              />
            </div>
            <div>
              <Label>Phone Number</Label>
              <Input
                value={toDetails.phone}
                onChange={(e) => setToDetails({...toDetails, phone: e.target.value})}
                placeholder="Enter phone number"
              />
            </div>
            <div className="col-span-2">
              <Label>Delivery Address</Label>
              <Input
                value={toDetails.address}
                onChange={(e) => setToDetails({...toDetails, address: e.target.value})}
                placeholder="Enter complete delivery address"
              />
            </div>
            <div>
              <Label>GSTIN (Optional)</Label>
              <Input
                value={toDetails.gst}
                onChange={(e) => setToDetails({...toDetails, gst: e.target.value})}
                placeholder="Enter GST number"
              />
            </div>
          </div>
        </div>

        {/* Transport Details */}
        <div className="p-4 bg-stone-50 border border-stone-200 rounded-lg">
          <h4 className="font-bold text-stone-700 mb-4 flex items-center gap-2">
            <Truck className="w-5 h-5" />
            Transport Details (Optional)
          </h4>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <Label>Vehicle Number</Label>
              <Input
                value={transportDetails.vehicleNo}
                onChange={(e) => setTransportDetails({...transportDetails, vehicleNo: e.target.value})}
                placeholder="e.g., PB-02-AB-1234"
              />
            </div>
            <div>
              <Label>Driver Name</Label>
              <Input
                value={transportDetails.driverName}
                onChange={(e) => setTransportDetails({...transportDetails, driverName: e.target.value})}
                placeholder="Enter driver name"
              />
            </div>
            <div>
              <Label>Driver Phone</Label>
              <Input
                value={transportDetails.driverPhone}
                onChange={(e) => setTransportDetails({...transportDetails, driverPhone: e.target.value})}
                placeholder="Driver contact"
              />
            </div>
          </div>
        </div>

        <div className="flex gap-3">
          <Button 
            onClick={handlePrint}
            className="bg-lime-700 text-white hover:bg-lime-800 flex items-center gap-2"
            disabled={!selectedFromWarehouse}
          >
            <FileText className="w-4 h-4" />
            Print Challan
          </Button>
          {onClose && (
            <Button variant="outline" onClick={onClose}>
              Cancel
            </Button>
          )}
        </div>
      </div>

      {/* Printable Challan */}
      <div className="challan-content bg-white p-8 border border-stone-200 rounded-lg" style={{ fontFamily: 'Arial, sans-serif' }}>
        {/* Letterhead Header */}
        <div className="border-b-4 border-double border-lime-700 pb-4 mb-6">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-3xl font-bold" style={{ color: '#4d7c0f', fontFamily: 'Georgia, serif', letterSpacing: '1px' }}>
                S.P SINGH AND SONS
              </h1>
              <p className="text-sm text-stone-600 mt-2 leading-relaxed">
                <strong>Regd Office:</strong> 1158, Kanak Mandi<br />
                Near Golden Temple, Amritsar<br />
                (Punjab) India - 143001
              </p>
            </div>
            <div className="text-right">
              <img src="/logo.jpeg" alt="SPS Groups" className="h-20 mb-2 ml-auto" style={{ objectFit: 'contain' }} />
              <p className="text-lg font-bold" style={{ color: '#4d7c0f' }}>SPS GROUPS</p>
            </div>
          </div>
          
          {/* Contact Row */}
          <div className="flex justify-between mt-4 pt-3 border-t border-stone-200 text-xs text-stone-600">
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-1">
                <Phone className="w-3 h-3" />
                +91 9815269088, +91 9463564199
              </span>
              <span className="flex items-center gap-1">
                <Mail className="w-3 h-3" />
                spsinghandsons@gmail.com
              </span>
            </div>
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-1">
                <Globe className="w-3 h-3" />
                www.amanbrand.in
              </span>
              <span><strong>GSTIN:</strong> 03AOIPS7062J1ZN</span>
            </div>
          </div>
        </div>

        {/* Challan Title */}
        <div className="text-center mb-6 py-4 bg-amber-50 rounded-lg border-2 border-amber-300">
          <h2 className="text-3xl font-bold text-amber-800 tracking-wide">DELIVERY CHALLAN</h2>
          <p className="text-sm text-amber-600 mt-1">(For Goods Dispatch)</p>
        </div>

        {/* Challan Details Row */}
        <div className="grid grid-cols-3 gap-4 mb-6 text-sm">
          <div className="p-3 bg-stone-50 rounded border border-stone-200">
            <p className="text-stone-500 text-xs">Challan No.</p>
            <p className="font-bold text-lg text-stone-800">{challanNo}</p>
          </div>
          <div className="p-3 bg-stone-50 rounded border border-stone-200">
            <p className="text-stone-500 text-xs">Date</p>
            <p className="font-bold text-lg text-stone-800">{currentDate}</p>
          </div>
          <div className="p-3 bg-stone-50 rounded border border-stone-200">
            <p className="text-stone-500 text-xs">Time</p>
            <p className="font-bold text-lg text-stone-800">{new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}</p>
          </div>
        </div>

        {/* FROM and TO Section */}
        <div className="grid grid-cols-2 gap-4 mb-6">
          {/* FROM Section */}
          <div className="p-4 border-2 border-lime-300 rounded-lg bg-lime-50">
            <h3 className="font-bold text-lime-800 mb-3 pb-2 border-b border-lime-200 flex items-center gap-2">
              <Building2 className="w-4 h-4" />
              FROM (Dispatch)
            </h3>
            <div className="text-sm space-y-1">
              <p className="font-semibold text-stone-800 text-lg">
                {selectedFromWarehouse?.warehouse_name || warehouse}
              </p>
              <p className="text-stone-600">
                {selectedFromWarehouse?.location || 'Amritsar, Punjab'}
              </p>
              <p className="text-stone-600">S.P Singh and Sons</p>
              <p className="text-stone-500 text-xs mt-2">GSTIN: 03AOIPS7062J1ZN</p>
            </div>
          </div>

          {/* TO Section */}
          <div className="p-4 border-2 border-amber-300 rounded-lg bg-amber-50">
            <h3 className="font-bold text-amber-800 mb-3 pb-2 border-b border-amber-200 flex items-center gap-2">
              <MapPin className="w-4 h-4" />
              TO (Receiver)
            </h3>
            <div className="text-sm space-y-2">
              <p className="font-semibold text-stone-800 text-lg">
                {toDetails.name || '_______________________'}
              </p>
              <p className="text-stone-600">
                {toDetails.address || '_______________________'}
              </p>
              <p className="text-stone-600">
                Ph: {toDetails.phone || '_______________________'}
              </p>
              {toDetails.gst && (
                <p className="text-stone-500 text-xs mt-2">GSTIN: {toDetails.gst}</p>
              )}
            </div>
          </div>
        </div>

        {/* Transport Details */}
        <div className="mb-6 p-3 border border-stone-300 rounded-lg bg-stone-50">
          <h3 className="font-bold text-stone-700 mb-2 text-sm">TRANSPORT DETAILS</h3>
          <div className="grid grid-cols-3 gap-4 text-sm">
            <div>
              <span className="text-stone-500">Vehicle No.:</span>
              <span className="font-semibold ml-2">{transportDetails.vehicleNo || '_____________'}</span>
            </div>
            <div>
              <span className="text-stone-500">Driver:</span>
              <span className="font-semibold ml-2">{transportDetails.driverName || '_____________'}</span>
            </div>
            <div>
              <span className="text-stone-500">Driver Ph.:</span>
              <span className="font-semibold ml-2">{transportDetails.driverPhone || '_____________'}</span>
            </div>
          </div>
        </div>

        {/* Item Details Table */}
        <div className="mb-6">
          <h3 className="font-bold text-stone-700 mb-3">ITEM DETAILS</h3>
          <table className="w-full border-collapse" style={{ fontSize: '12px' }}>
            <thead>
              <tr style={{ backgroundColor: '#4d7c0f', color: 'white' }}>
                <th className="text-left p-3 border border-stone-400" style={{ width: '50px' }}>S.No</th>
                <th className="text-left p-3 border border-stone-400">Product Name</th>
                <th className="text-left p-3 border border-stone-400">Category</th>
                <th className="text-center p-3 border border-stone-400">Quantity (kg)</th>
                <th className="text-left p-3 border border-stone-400">Remarks</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((trans, index) => {
                const product = getProductForTransaction(trans);
                return (
                  <tr key={trans.id || index}>
                    <td className="p-3 border border-stone-300 text-center">{index + 1}</td>
                    <td className="p-3 border border-stone-300 font-semibold">{trans.product_name || '—'}</td>
                    <td className="p-3 border border-stone-300">{product.category || '—'}</td>
                    <td className="p-3 border border-stone-300 text-center font-bold">{trans.quantity?.toFixed(2) || '—'}</td>
                    <td className="p-3 border border-stone-300">Dispatched</td>
                  </tr>
                );
              })}
              {/* Add empty rows if less than 3 items */}
              {transactions.length < 3 && Array.from({ length: 3 - transactions.length }).map((_, i) => (
                <tr key={`empty-${i}`}>
                  <td className="p-3 border border-stone-300 text-center">{transactions.length + i + 1}</td>
                  <td className="p-3 border border-stone-300"></td>
                  <td className="p-3 border border-stone-300"></td>
                  <td className="p-3 border border-stone-300"></td>
                  <td className="p-3 border border-stone-300"></td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr style={{ backgroundColor: '#fef3c7' }}>
                <td colSpan={3} className="p-3 border border-stone-400 text-right font-bold">
                  TOTAL QUANTITY:
                </td>
                <td className="p-3 border border-stone-400 text-center font-bold text-lg">
                  {totalQuantity.toFixed(2)} kg
                </td>
                <td className="p-3 border border-stone-400"></td>
              </tr>
            </tfoot>
          </table>
        </div>

        {/* Terms & Conditions */}
        <div className="mb-6 p-3 bg-stone-50 rounded border border-stone-200 text-xs text-stone-600">
          <p className="font-bold mb-1">Terms & Conditions:</p>
          <ol className="list-decimal list-inside space-y-1">
            <li>Goods once sold will not be taken back.</li>
            <li>All disputes are subject to Amritsar jurisdiction.</li>
            <li>Please check goods at the time of delivery.</li>
            <li>E. & O.E. (Errors and Omissions Excepted)</li>
          </ol>
        </div>

        {/* Signature Section */}
        <div className="mt-8 pt-6 border-t-2 border-stone-300 signature-section">
          <div className="grid grid-cols-3 gap-8 text-sm text-stone-600">
            <div className="text-center">
              <p className="mb-12"><strong>Receiver's Signature</strong></p>
              <div className="border-t border-stone-400 pt-2">
                <p>Name: ___________________</p>
                <p className="mt-1">Date: ___________________</p>
              </div>
            </div>
            <div className="text-center">
              <p className="mb-12"><strong>Driver's Signature</strong></p>
              <div className="border-t border-stone-400 pt-2">
                <p>Name: ___________________</p>
                <p className="mt-1">Date: ___________________</p>
              </div>
            </div>
            <div className="text-center">
              <p className="mb-12"><strong>For S.P Singh and Sons</strong></p>
              <div className="border-t border-stone-400 pt-2">
                <p>Authorized Signatory</p>
                <p className="mt-1">Date: ___________________</p>
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-8 pt-4 border-t border-stone-200 text-center">
          <p className="text-xs text-stone-500">
            This is a computer-generated challan from SPS Groups Inventory Management System.
          </p>
          <p className="text-xs text-stone-400 mt-1">
            Generated on {new Date().toLocaleString('en-IN')} • © {new Date().getFullYear()} S.P Singh and Sons
          </p>
        </div>
      </div>
    </div>
  );
};

export default PrintChallan;
