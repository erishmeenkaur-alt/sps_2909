import React, { useState } from 'react';
import { Building2, Phone, Mail, Globe, FileText, Truck } from 'lucide-react';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Button } from './ui/button';

export const PrintChallan = ({ transaction, product, warehouse, onClose }) => {
  const [receiverDetails, setReceiverDetails] = useState({
    name: '',
    address: '',
    phone: '',
    vehicleNo: '',
    driverName: ''
  });

  const handlePrint = () => {
    window.print();
  };

  const currentDate = new Date().toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'long',
    year: 'numeric'
  });

  const challanNo = `CH-${Date.now().toString().slice(-8)}`;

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
            padding: 20px;
          }
          @page {
            size: A4;
            margin: 10mm;
          }
        }
        @media screen {
          .challan-content {
            max-width: 800px;
            margin: 0 auto;
          }
        }
      `}</style>

      {/* Receiver Details Form - Only shown on screen */}
      <div className="no-print mb-6 p-4 bg-amber-50 border border-amber-200 rounded-lg">
        <h4 className="font-bold text-amber-800 mb-4 flex items-center gap-2">
          <Truck className="w-5 h-5" />
          Enter Receiver/Transport Details
        </h4>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <Label>Receiver Name *</Label>
            <Input
              value={receiverDetails.name}
              onChange={(e) => setReceiverDetails({...receiverDetails, name: e.target.value})}
              placeholder="Enter receiver name"
            />
          </div>
          <div>
            <Label>Phone Number</Label>
            <Input
              value={receiverDetails.phone}
              onChange={(e) => setReceiverDetails({...receiverDetails, phone: e.target.value})}
              placeholder="Enter phone number"
            />
          </div>
          <div className="col-span-2">
            <Label>Delivery Address *</Label>
            <Input
              value={receiverDetails.address}
              onChange={(e) => setReceiverDetails({...receiverDetails, address: e.target.value})}
              placeholder="Enter delivery address"
            />
          </div>
          <div>
            <Label>Vehicle Number</Label>
            <Input
              value={receiverDetails.vehicleNo}
              onChange={(e) => setReceiverDetails({...receiverDetails, vehicleNo: e.target.value})}
              placeholder="e.g., PB-02-AB-1234"
            />
          </div>
          <div>
            <Label>Driver Name</Label>
            <Input
              value={receiverDetails.driverName}
              onChange={(e) => setReceiverDetails({...receiverDetails, driverName: e.target.value})}
              placeholder="Enter driver name"
            />
          </div>
        </div>
        <div className="flex gap-3 mt-4">
          <Button 
            onClick={handlePrint}
            className="bg-lime-700 text-white hover:bg-lime-800 flex items-center gap-2"
            disabled={!receiverDetails.name || !receiverDetails.address}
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
            <p className="text-stone-500 text-xs">From Warehouse</p>
            <p className="font-bold text-lg text-stone-800">{warehouse}</p>
          </div>
        </div>

        {/* Receiver Details */}
        <div className="mb-6 p-4 border-2 border-stone-300 rounded-lg">
          <h3 className="font-bold text-stone-700 mb-3 pb-2 border-b border-stone-200">RECEIVER DETAILS</h3>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-stone-500">Name:</p>
              <p className="font-semibold text-stone-800">{receiverDetails.name || '___________________'}</p>
            </div>
            <div>
              <p className="text-stone-500">Phone:</p>
              <p className="font-semibold text-stone-800">{receiverDetails.phone || '___________________'}</p>
            </div>
            <div className="col-span-2">
              <p className="text-stone-500">Delivery Address:</p>
              <p className="font-semibold text-stone-800">{receiverDetails.address || '___________________'}</p>
            </div>
          </div>
        </div>

        {/* Transport Details */}
        <div className="mb-6 p-4 border-2 border-stone-300 rounded-lg">
          <h3 className="font-bold text-stone-700 mb-3 pb-2 border-b border-stone-200">TRANSPORT DETAILS</h3>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-stone-500">Vehicle No.:</p>
              <p className="font-semibold text-stone-800">{receiverDetails.vehicleNo || '___________________'}</p>
            </div>
            <div>
              <p className="text-stone-500">Driver Name:</p>
              <p className="font-semibold text-stone-800">{receiverDetails.driverName || '___________________'}</p>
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
              <tr>
                <td className="p-3 border border-stone-300 text-center">1</td>
                <td className="p-3 border border-stone-300 font-semibold">{transaction?.product_name || product?.product_name || '—'}</td>
                <td className="p-3 border border-stone-300">{product?.category || '—'}</td>
                <td className="p-3 border border-stone-300 text-center font-bold text-lg">{transaction?.quantity?.toFixed(2) || '—'}</td>
                <td className="p-3 border border-stone-300">Dispatched</td>
              </tr>
              {/* Empty rows for additional items if needed */}
              <tr>
                <td className="p-3 border border-stone-300 text-center">2</td>
                <td className="p-3 border border-stone-300"></td>
                <td className="p-3 border border-stone-300"></td>
                <td className="p-3 border border-stone-300"></td>
                <td className="p-3 border border-stone-300"></td>
              </tr>
              <tr>
                <td className="p-3 border border-stone-300 text-center">3</td>
                <td className="p-3 border border-stone-300"></td>
                <td className="p-3 border border-stone-300"></td>
                <td className="p-3 border border-stone-300"></td>
                <td className="p-3 border border-stone-300"></td>
              </tr>
            </tbody>
            <tfoot>
              <tr style={{ backgroundColor: '#fef3c7' }}>
                <td colSpan={3} className="p-3 border border-stone-400 text-right font-bold">
                  TOTAL QUANTITY:
                </td>
                <td className="p-3 border border-stone-400 text-center font-bold text-lg">
                  {transaction?.quantity?.toFixed(2) || '—'} kg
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
        <div className="mt-8 pt-6 border-t-2 border-stone-300">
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
